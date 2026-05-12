# core/safety_escalation.py - اكتشاف الحالات الحرجة والتصعيد الفوري

from typing import Dict, List, Tuple
import re


# كلمات مفتاحية حرجة (يجب تصعيدها فوراً للطبيب)
CRITICAL_KEYWORDS = {
    "high": [
        "دوخة", "دوار", "إغماء", "فقدان وعي",
        "ألم صدر", "ضيق تنفس", "نبض سريع"
    ],
    "medium": [
        "هبوط", "سكر منخفض", "صداع شديد",
        "تقيؤ", "إسهال شديد", "حمى"
    ],
    "low": [
        "ما أكلت", "لم آكل", "صيام", "جوع شديد"
    ]
}


class SafetyEscalationEngine:
    """
    يفحص كل رسالة للمريض.
    إذا تم اكتشاف حالة حرجة، يتم إخطار الطبيب فوراً.
    """
    
    def __init__(self, notify_doctor_callback=None):
        self.notify_doctor = notify_doctor_callback
        self.escalation_log = []
    
    def check_message(self, message: str) -> Dict:
        """
        يفحص الرسالة ويعيد:
        {
            "escalate": True/False,
            "level": "high"/"medium"/"low",
            "triggered_words": ["word1", "word2"],
            "action": "notify_doctor" / "warn_patient" / "none",
            "patient_reply": str
        }
        """
        message_lower = message.lower()
        
        for level, keywords in CRITICAL_KEYWORDS.items():
            triggered = [kw for kw in keywords if kw in message_lower]
            if triggered:
                return self._create_escalation_response(level, triggered)
        
        return {
            "escalate": False,
            "level": "none",
            "triggered_words": [],
            "action": "none",
            "patient_reply": None
        }
    
    def _create_escalation_response(self, level: str, triggered_words: List[str]) -> Dict:
        if level == "high":
            return {
                "escalate": True,
                "level": "high",
                "triggered_words": triggered_words,
                "action": "notify_doctor_immediately",
                "patient_reply": "⚠️ **تنبيه عاجل**\nما ذكرته قد يكون عرضاً مهماً. سأبلغ طبيبك فوراً. إذا كانت الحالة طارئة، يرجى الاتصال بالإسعاف فوراً."
            }
        elif level == "medium":
            return {
                "escalate": True,
                "level": "medium",
                "triggered_words": triggered_words,
                "action": "notify_doctor",
                "patient_reply": "📋 تم تسجيل ما ذكرته. سأخبر طبيبك في أقرب وقت. يُرجى مراقبة الأعراض وإبلاغ الطبيب إذا تفاقمت."
            }
        else:  # low
            return {
                "escalate": True,
                "level": "low",
                "triggered_words": triggered_words,
                "action": "warn_patient",
                "patient_reply": "💡 ملاحظة: يبدو أنك لم تلتزم بالخطة اليوم. تذكر أن انتظامك مهم لتحقيق هدفك. هل تحتاج مساعدة في تحضير وجباتك؟"
            }
    
    def log_escalation(self, patient_id: str, message: str, result: Dict):
        """تسجيل التصعيد للتدقيق"""
        import datetime
        self.escalation_log.append({
            "timestamp": datetime.datetime.now().isoformat(),
            "patient_id": patient_id,
            "message": message,
            "result": result
        })
        # هنا يمكن حفظه في ملف أو قاعدة بيانات


# وظيفة مساعدة سريعة للاستخدام المباشر
def quick_check(message: str) -> Tuple[bool, str]:
    """
    فحص سريع: تعيد (هل هناك حالة حرجة؟، رد للمريض)
    """
    engine = SafetyEscalationEngine()
    result = engine.check_message(message)
    if result["escalate"]:
        return True, result["patient_reply"]
    return False, None