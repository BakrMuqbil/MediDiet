# main.py - المدخل الرئيسي للنظام (واجهة سطر أوامر أولاً)

import os
import sys
import time
import argparse
from pathlib import Path

# تحميل متغيرات البيئة قبل الاستدعاءات الأخرى
from dotenv import load_dotenv

# تصحيح مسارات الاستدعاء لتبدأ من app (Absolute Imports)
from app.services.patient_context import PatientContext
from app.core.safety_escalation import SafetyEscalationEngine
from app.core.permission_layer import PermissionLayer
from app.core.llm_extractor import LLMExtractor
from app.core.deterministic_calculator import DeterministicCalculator
from app.core.confidence_scorer import ConfidenceScorer
from app.core.explainability import ExplainabilityLayer
from app.db.repositories.audit_replay import AuditReplaySystem
sys.path.insert(0, str(Path(__file__).parent))
load_dotenv()

# إعدادات
PATIENTS_ROOT = os.getenv("PATIENTS_ROOT", "./patients")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")


class NutritionAgent:
    """الوكيل الذكي الرئيسي لطبيب التغذية"""

    def __init__(self, patient_id: str):
        self.patient_id = patient_id
        self.context = PatientContext(patient_id, PATIENTS_ROOT)
        self.safety = SafetyEscalationEngine()
        self.permission = PermissionLayer()
        self.extractor = LLMExtractor()
        self.calculator = DeterministicCalculator()
        self.confidence_scorer = ConfidenceScorer()
        self.explainer = ExplainabilityLayer()
        self.audit = AuditReplaySystem()

    def process_message(self, user_input: str) -> str:
        """معالجة رسالة المريض وإرجاع الرد المناسب"""
        start_time = time.time()

        # ========== الطبقة 1: فحص الحالات الحرجة ==========
        escalation = self.safety.check_message(user_input)
        if escalation["escalate"]:
            self.audit.log(
                patient_id=self.patient_id,
                user_input=user_input,
                llm_raw="",
                extraction={},
                deterministic={},
                confidence=0.0,
                permission={},
                escalation=escalation,
                rules_fired=["escalation"],
                final_reply=escalation["patient_reply"],
                model="safety_engine",
                response_time_ms=int((time.time() - start_time) * 1000),
                explanation=self.explainer.explain_escalation(
                    escalation["triggered_words"], escalation["level"]
                ),
            )
            return escalation["patient_reply"]

        # ========== الطبقة 1.5: منع المكملات ==========
        SUPPLEMENT_KEYWORDS = ["فيتامين", "مكمل", "حبة دواء", "دواء", "علاج"]
        if any(kw in user_input.lower() for kw in SUPPLEMENT_KEYWORDS):
            reply = "❌ لا يمكنني تقديم اقتراحات حول المكملات الغذائية. هذا السؤال يتطلب مراجعة طبيبك."
            self.audit.log(
                patient_id=self.patient_id,
                user_input=user_input,
                llm_raw="",
                extraction={},
                deterministic={},
                confidence=0.0,
                permission={"blocked": True},
                escalation={"escalate": False},
                rules_fired=["supplement_blocked"],
                final_reply=reply,
                model="rule_engine",
                response_time_ms=int((time.time() - start_time) * 1000),
                explanation={"type": "permission_denied"},
            )
            self.context.add_conversation(user_input, reply, "")
            return reply

        # ========== الطبقة 2: استخراج الطعام ==========
        extraction = self.extractor.extract_food(user_input)

        # ========== الطبقة 3: حساب السعرات ==========
        foods = extraction.get("foods", [])
        total_calories = 0
        calculation_details = []

        for food in foods:
            name = food.get("name", "")
            qty = food.get("quantity", 1)
            if qty is None:
                qty = 1
            try:
                qty = float(qty)
                if qty <= 0:
                    qty = 1
            except (ValueError, TypeError):
                qty = 1

            if name and name != "unknown" and name != "أكل":
                calories = self.calculator.get_calories(name, qty, "piece")
                total_calories += calories
                calculation_details.append(
                    {"name": name, "calories": calories, "quantity": qty}
                )

        # ========== الطبقة 4: المقارنة ==========
        target = self.context.get_daily_calories_target()
        today_calories = self.context.get_today_calories()
        comparison = self.calculator.compare_with_plan(
            today_calories + total_calories, target
        )

        # ========== الطبقة 5: درجة الثقة ==========
        ext_confidence = self.confidence_scorer.score_extraction(extraction)
        calc_confidences = []
        for food in foods:
            qty = food.get("quantity", 1)
            if qty is None:
                qty = 1
            calc_confidences.append(
                self.confidence_scorer.score_calculation(
                    food.get("name", ""), qty, "piece"
                )
            )
        final_confidence = self.confidence_scorer.get_final_confidence(
            ext_confidence, calc_confidences
        )

        # ========== الطبقة 6: بناء الرد ==========
        if final_confidence < 0.5:
           reply = f"⚠️ لم أستطع تحديد وجبتك بدقة. هل يمكنك إعادة كتابتها بشكل أوضح؟"
        elif total_calories > 0 and calculation_details:
            reply = f"✅ تم تسجيل وجبتك:\n"
            
            # --- الكود المعدل: إضافة الوسيطات المطلوبة للدالة ---
            for item in calculation_details:
                reply += f"  • {item['name']}: {item['calories']} سعرة\n"
                self.context.add_food_entry(
                    food_text=item['name'],
                    calories=item['calories'],
                    protein=0,
                    carbs=0,
                    fat=0,
                    extracted=str(item), # الوسيط الناقص 1
                    confidence=final_confidence # الوسيط الناقص 2
                )
            # ---------------------------------------------------------
            
            reply += (
                f"\n📊 مجموع اليوم: {today_calories + total_calories} / {target} سعرة\n"
            )
            reply += f"💡 {comparison['advice']}"
        else:
            reply = f"❓ لم أتعرف على الطعام في '{user_input}'. هل يمكنك توضيح أكثر؟"

        if 0.5 <= final_confidence < 0.6:
            reply += f"\n\n⚠️ {self.confidence_scorer.get_confidence_message(final_confidence)}"

        # ========== الطبقة 7: التفسير ==========
        explanation_components = []
        for item in calculation_details:
            explanation_components.append(
                self.explainer.explain_calculation(
                    item["name"], item["quantity"], item["calories"], "USDA", 0.8
                )
            )
        if explanation_components:
            explanation = self.explainer.generate_full_explanation(
                explanation_components
            )
        else:
            explanation = {"type": "none", "message": "لم يتم التعرف على أي طعام"}

        # ========== الطبقة 8: التدقيق ==========
        response_time = int((time.time() - start_time) * 1000)
        self.audit.log(
            patient_id=self.patient_id,
            user_input=user_input,
            llm_raw=str(extraction),
            extraction=extraction,
            deterministic=comparison,
            confidence=final_confidence,
            permission={"action": "calculate_calories", "allowed": True},
            escalation=escalation,
            rules_fired=[],
            final_reply=reply,
            model=os.getenv("OPENROUTER_MODEL", "gemini-2.0-flash"),
            response_time_ms=response_time,
            explanation=explanation,
        )

        # حفظ المحادثة
        self.context.add_conversation(user_input, reply, "")

        return reply

    def run_cli(self):
        """تشغيل واجهة سطر الأوامر للتفاعل المباشر"""
        print("=" * 50)
        print(f"🤖 مرحباً {self.context.profile.get('name', 'المريض')}")
        print(
            f"🎯 هدفك: {self.context.get_current_weight()}kg → {self.context.get_target_weight()}kg"
        )
        print("=" * 50)
        print("أدخل وجبتك (أو 'خروج' للإنهاء):")

        while True:
            user_input = input("\n🍽️  أنت: ").strip()
            if user_input.lower() in ["خروج", "exit", "quit"]:
                print("👋 إلى اللقاء! تذكر متابعة خطتك الغذائية.")
                break

            reply = self.process_message(user_input)
            print(f"\n🤖 المساعد: {reply}")

    def close(self):
        self.context.close()
        self.audit.close()


def main():
    parser = argparse.ArgumentParser(description="AI Agent لطبيب التغذية")
    parser.add_argument(
        "--patient", required=True, help="معرف المريض (مثال: patient_001)"
    )
    args = parser.parse_args()

    try:
        agent = NutritionAgent(args.patient)
        agent.run_cli()
        agent.close()
    except FileNotFoundError as e:
        print(f"❌ خطأ: {e}")
        print(
            f"تأكد من وجود مجلد patients/{args.patient}/ مع ملفات profile.json و diet_plan.json"
        )
    except KeyboardInterrupt:
        print("\n👋 تم الإنهاء.")
    except Exception as e:
        print(f"❌ خطأ غير متوقع: {e}")


if __name__ == "__main__":
    main()
