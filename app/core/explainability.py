# core/explainability.py - تفسير سبب قرارات الـ AI (لطبيب فقط)

from typing import Dict, List, Any
import json


class ExplainabilityLayer:
    """
    يقدم تفسيراً لكل رد من الـ AI، مخفياً عن المريض، ويظهر للطبيب.
    هذا يبني الثقة ويسمح بتصحيح الأخطاء.
    """
    
    def __init__(self):
        self.explanations = []
    
    def explain_calculation(self, food_name: str, quantity: float, calories: float,
                           source: str = "USDA", confidence: float = 0.8) -> Dict:
        """
        تفسير كيفية حساب السعرات
        """
        return {
            "type": "calculation",
            "food": food_name,
            "quantity": quantity,
            "calories": calories,
            "source": source,
            "confidence": confidence,
            "reason": f"تم حساب {calories} سعرة لـ {quantity} من {food_name} بناءً على قاعدة بيانات {source}."
        }
    
    def explain_rule_trigger(self, rule_name: str, condition: str, action: str,
                            patient_data: Dict = None) -> Dict:
        """
        تفسير سبب تفعيل قاعدة معينة
        """
        return {
            "type": "rule_trigger",
            "rule_name": rule_name,
            "condition": condition,
            "action": action,
            "reason": f"تم تفعيل القاعدة '{rule_name}' لأن {condition}."
        }
    
    def explain_permission_denied(self, action: str, permission_data: Dict) -> Dict:
        """
        تفسير سبب رفض الإجراء
        """
        return {
            "type": "permission_denied",
            "action": action,
            "permission_level": permission_data,
            "reason": f"الإجراء '{action}' غير مسموح به للأمان الطبي. يتطلب موافقة الطبيب."
        }
    
    def explain_escalation(self, triggered_words: List[str], level: str) -> Dict:
        """
        تفسير سبب تصعيد الحالة للطبيب
        """
        return {
            "type": "escalation",
            "level": level,
            "triggered_words": triggered_words,
            "reason": f"تم التصعيد لأن الكلمات الحرجة {triggered_words} تم اكتشافها في رسالة المريض."
        }
    
    def explain_low_confidence(self, confidence: float, factors: List[str]) -> Dict:
        """
        تفسير سبب انخفاض درجة الثقة
        """
        return {
            "type": "low_confidence",
            "confidence": confidence,
            "factors": factors,
            "reason": f"درجة الثقة منخفضة ({confidence}) بسبب: {', '.join(factors)}."
        }
    
    def generate_full_explanation(self, components: List[Dict]) -> Dict:
        """
        دمج تفسيرات متعددة في تقرير واحد
        """
        return {
            "timestamp": self._get_timestamp(),
            "components": components,
            "summary": self._summarize(components)
        }
    
    def _get_timestamp(self) -> str:
        import datetime
        return datetime.datetime.now().isoformat()
    
    def _summarize(self, components: List[Dict]) -> str:
        """توليد ملخص قصير للتقرير"""
        if not components:
            return "لا توجد تفسيرات متاحة."
        
        main_reasons = []
        for comp in components:
            if comp.get("type") == "rule_trigger":
                main_reasons.append(comp.get("reason", ""))
            elif comp.get("type") == "low_confidence":
                main_reasons.append(comp.get("reason", ""))
        
        if main_reasons:
            return " | ".join(main_reasons[:2])  # أول سببين فقط
        
        return "تم اتخاذ القرار بناءً على القواعد والمعايير المحددة."


# وظيفة مساعدة لعرض التفسير للطبيب
def format_for_doctor(explanation: Dict) -> str:
    """تنسيق التفسير ليكون مقروءاً للطبيب"""
    return json.dumps(explanation, indent=2, ensure_ascii=False)