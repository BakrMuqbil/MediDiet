# core/deterministic_calculator.py - حسابات حتمية (بدون LLM)

import json
from pathlib import Path
from typing import Dict, Tuple, Optional


class DeterministicCalculator:
    """
    يقوم بجميع الحسابات باستخدام كود حتمي (ليس LLM).
    يحسب السعرات، يقارن مع الخطة، ويحدد المغذيات.
    """
    
    def __init__(self, knowledge_path: str = "./config/general_knowledge.yaml"):
        self.knowledge = self._load_knowledge()
        # قاموس سعرات الأطعمة الشائعة (يمكن توسيعه)
        self.food_calories = self._build_food_calories_dict()
    
    def _load_knowledge(self) -> Dict:
        """تحميل المعرفة الغذائية من ملف YAML"""
        try:
            import yaml
            path = Path(knowledge_path)
            if path.exists():
                with open(path, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f)
        except:
            pass
        return {}
    
    def _build_food_calories_dict(self) -> Dict[str, float]:
        """يبني قاموس سعرات لكل 100 جرام من الأطعمة الشائعة"""
        common = self.knowledge.get("common_foods_kcal_per_100g", {})
        # إضافة قيم افتراضية إذا لم توجد
        defaults = {
            "رز": 130, "خبز": 250, "دجاج": 165, "بيض": 155,
            "تمر": 282, "موز": 89, "زيت": 884, "لوز": 579,
            "جبنة": 98, "زبادي": 61, "تفاح": 52, "برتقال": 47
        }
        defaults.update(common)
        return defaults
    
    def get_calories(self, food_name: str, quantity: float, unit: str = "piece") -> float:
        """
        حساب سعرات طعام معين.
        unit يمكن أن يكون: piece, gram, spoon, cup
        """
        food_key = self._normalize_food_name(food_name)
        kcal_per_100g = self.food_calories.get(food_key, 100)  # افتراضي 100 سعرة
        
        # تحويل الكمية إلى جرامات تقريبية
        grams = self._convert_to_grams(quantity, unit, food_key)
        
        # حساب السعرات (حتمي: LLM لا يقوم بهذا أبداً)
        calories = (grams / 100) * kcal_per_100g
        return round(calories, 1)
    
    def _normalize_food_name(self, name: str) -> str:
        """تطبيع اسم الطعام للمقارنة"""
        name = name.lower().strip()
        # إزالة التشكيل البسيط
        name = name.replace("ة", "ه")
        
        # مرادفات شائعة
        synonyms = {
            "موزة": "موز", "تفاحة": "تفاح", "برتقالة": "برتقال",
            "دجاجة": "دجاج", "بيضة": "بيض", "خبزة": "خبز"
        }
        return synonyms.get(name, name)
    
    def _convert_to_grams(self, quantity: float, unit: str, food: str) -> float:
        """تحويل كميات تقريبية إلى جرامات"""
        if unit == "gram" or unit == "g":
            return quantity
        elif unit == "piece" or unit == "حبة":
            # متوسط وزن الحبة حسب نوع الطعام
            piece_weights = {"تمر": 15, "موز": 120, "بيض": 50, "تفاح": 150, "برتقال": 130}
            return quantity * piece_weights.get(food, 100)
        elif unit == "spoon" or unit == "ملعقة":
            return quantity * 15
        elif unit == "cup" or unit == "كوب":
            return quantity * 200
        else:
            return quantity * 100  # افتراضي
    
    def get_macros(self, food_name: str, calories: float) -> Tuple[float, float, float]:
        """
        تقدير تقريبي للمغذيات الكبرى (بروتين، كارب، دهون)
        """
        # تقدير مبسط (في الحقيقة يحتاج قاعدة بيانات أفضل)
        if "دجاج" in food_name or "لحم" in food_name or "بيض" in food_name:
            protein = calories * 0.35 / 4
            fat = calories * 0.35 / 9
            carbs = calories * 0.30 / 4
        elif "رز" in food_name or "خبز" in food_name or "تمر" in food_name:
            protein = calories * 0.10 / 4
            fat = calories * 0.05 / 9
            carbs = calories * 0.85 / 4
        else:
            protein = calories * 0.15 / 4
            fat = calories * 0.20 / 9
            carbs = calories * 0.65 / 4
        
        return round(protein, 1), round(carbs, 1), round(fat, 1)
    
    def compare_with_plan(self, total_calories: float, target_calories: int) -> Dict:
        """يقارن السعرات المستهلكة مع الخطة ويعيد تقييماً"""
        remaining = target_calories - total_calories
        
        if remaining > 500:
            status = "low"
            advice = "تحتاج إلى تناول المزيد اليوم لتحقيق هدف زيادة الوزن."
        elif remaining < -200:
            status = "high"
            advice = "تناولت سعرات عالية اليوم. لا بأس أحياناً، لكن حاول الالتزام بالخطة."
        elif remaining < 0:
            status = "slightly_high"
            advice = "قريب جداً من الهدف. ممتاز!"
        else:
            status = "good"
            advice = "أنت على الطريق الصحيح."
        
        return {
            "total_calories": total_calories,
            "target_calories": target_calories,
            "remaining": remaining,
            "status": status,
            "advice": advice
        }

def safe_get_calories(food_name: str, quantity, unit: str = "piece") -> float:
    """
    نسخة آمنة من get_calories تتعامل مع الكميات من أي نوع
    """
    # تأكد من أن الكمية رقم
    if quantity is None:
        quantity = 1
    try:
        quantity = float(quantity)
    except (ValueError, TypeError):
        quantity = 1
    
    if quantity <= 0:
        quantity = 1
    
    calc = DeterministicCalculator()
    return calc.get_calories(food_name, quantity, unit)
# وظيفة مساعدة سريعة
def calculate_meal(foods: list) -> Dict:
    """حساب سعرات وجبة من قائمة أطعمة"""
    calc = DeterministicCalculator()
    total = 0
    details = []
    
    for food in foods:
        name = food.get("name", "")
        qty = food.get("quantity", 1)
        calories = calc.get_calories(name, qty, "piece")
        total += calories
        details.append({"name": name, "calories": calories})
    
    return {"total": total, "details": details}