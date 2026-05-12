# core/permission_layer.py - طبقة صلاحيات الـ AI

import json
from pathlib import Path
from typing import Dict, Tuple


class PermissionLayer:
    """
    يتحقق مما إذا كان الـ AI مسموحاً له بتنفيذ إجراء معين.
    بعض الإجراءات تتطلب موافقة الطبيب (مثل تعديل الخطة).
    """
    # أضف هذه القائمة في بداية الملف
FORBIDDEN_KEYWORDS = [
    "فيتامين", "مكمل", "حبة", "دواء", "علاج",
    "vitamin", "supplement", "pill", "medicine"
]

def is_supplement_request(message: str) -> bool:
    """تتحقق مما إذا كان الطلب يتعلق بمكمل غذائي"""
    message_lower = message.lower()
    for keyword in FORBIDDEN_KEYWORDS:
        if keyword in message_lower:
            return True
    return False

    def __init__(self, config_path: str = "./config/doctor_permissions.json"):
        self.config_path = Path(config_path)
        self.permissions = self._load_permissions()
    
    def _load_permissions(self) -> Dict:
        if self.config_path.exists():
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        # إعدادات افتراضية آمنة إذا لم يوجد الملف
        return {
            "permissions": {
                "calculate_calories": {"allowed": True, "requires_approval": False},
                "modify_diet_plan": {"allowed": False, "requires_approval": True},
                "suggest_supplement": {"allowed": False, "requires_approval": True},
                "interpret_lab_result": {"allowed": False, "requires_approval": True},
                "detect_danger": {"allowed": True, "requires_approval": False},
                "send_alert": {"allowed": True, "requires_approval": False},
                "answer_general_questions": {"allowed": True, "requires_approval": False}
            }
        }
    
    def check(self, action: str) -> Tuple[bool, bool, str]:
        """
        تعيد: (مسموح؟, يحتاج موافقة؟, رسالة الرفض)
        """
        perms = self.permissions.get("permissions", {})
        
        if action not in perms:
            return False, False, f"⚠️ الإجراء '{action}' غير معروف. تم الرفض للأمان."
        
        action_perms = perms[action]
        
        if not action_perms.get("allowed", False):
            return False, action_perms.get("requires_approval", False), f"❌ الإجراء '{action}' غير مسموح به. سيتم إخطار الطبيب."
        
        return True, action_perms.get("requires_approval", False), ""
    
    def get_allowed_actions(self) -> list:
        """تعيد قائمة الإجراءات المسموحة"""
        perms = self.permissions.get("permissions", {})
        return [action for action, data in perms.items() if data.get("allowed", False)]
    
    def get_blocked_actions(self) -> list:
        """تعيد قائمة الإجراءات الممنوعة"""
        perms = self.permissions.get("permissions", {})
        return [action for action, data in perms.items() if not data.get("allowed", False)]


# وظيفة مساعدة للاستخدام السريع
def is_allowed(action: str) -> bool:
    layer = PermissionLayer()
    allowed, _, _ = layer.check(action)
    return allowed