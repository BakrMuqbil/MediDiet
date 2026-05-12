# core/confidence_scorer.py - حساب درجة الثقة لكل رد

from typing import Dict, List


class ConfidenceScorer:
    """
    يحسب درجة الثقة (0.0 إلى 1.0) لقرارات الـ AI بناءً على عوامل متعددة.
    كلما انخفضت الثقة، يُطلب من المريض مراجعة الطبيب.
    """
    
    def __init__(self):
        self.factors = []
    
    def score_extraction(self, extraction_result: Dict) -> float:
        """
        حساب ثقة استخراج الطعام من LLM
        """
        score = 1.0
        
        # عامل 1: وجود خطأ في التحليل
        if extraction_result.get("parse_error"):
            score -= 0.5
        
        # عامل 2: عدد الأطعمة المستخرجة
        foods = extraction_result.get("foods", [])
        if len(foods) == 0:
            score -= 0.6
        
        # عامل 3: وجود كميات غير معروفة
        for food in foods:
            if food.get("quantity") is None:
                score -= 0.2
        
        # عامل 4: وجود طعام غير معروف
        for food in foods:
            if food.get("name") == "unknown":
                score -= 0.3
        
        return max(0.0, min(1.0, score))
    
    def score_calculation(self, food_name: str, quantity: float, unit: str) -> float:
        """
        حساب ثقة حساب السعرات لطعام معين
        """
        score = 1.0
        
        # هل الطعام في قاعدة البيانات؟
        if self._is_food_in_database(food_name):
            score += 0.05
        else:
            score -= 0.3
        
        # دقة الوحدة
        if unit in ["gram", "g", "piece"]:
            pass  # دقيق
        elif unit in ["spoon", "ملعقة", "cup", "كوب"]:
            score -= 0.1  # تقدير تقريبي
        else:
            score -= 0.2
        
        # الكمية منطقية؟
        if quantity and quantity > 0:
            if quantity > 10 and unit == "piece":
                score -= 0.15  # كمية كبيرة جداً
        else:
            score -= 0.4
        
        return max(0.0, min(1.0, score))
    
    def _is_food_in_database(self, food_name: str) -> bool:
        """تحقق مما إذا كان الطعام موجوداً في قاعدة البيانات"""
        # هذه وظيفة مبسطة - يمكن توسيعها للاتصال بـ USDA
        common_foods = ["رز", "خبز", "دجاج", "بيض", "تمر", "موز", "تفاح", "برتقال", "لوز", "جبنة", "زبادي", "زيت"]
        return food_name in common_foods or food_name.replace("ة", "ه") in common_foods
    
    def get_final_confidence(self, extraction_score: float, calculation_scores: List[float]) -> float:
        """
        دمج جميع درجات الثقة في درجة نهائية واحدة
        """
        if not calculation_scores:
            avg_calc = 0.5
        else:
            avg_calc = sum(calculation_scores) / len(calculation_scores)
        
        # الترجيح: الاستخراج أهم من الحساب الفردي
        final = (extraction_score * 0.6) + (avg_calc * 0.4)
        
        return round(final, 2)
    
    def get_confidence_message(self, confidence: float) -> str:
        """
        يعيد رسالة مناسبة للمريض بناءً على درجة الثقة
        """
        if confidence >= 0.9:
            return "✅ دقة عالية"
        elif confidence >= 0.7:
            return "📊 دقة جيدة"
        elif confidence >= 0.5:
            return "⚠️ دقة متوسطة – قد يكون هناك خطأ بسيط"
        else:
            return "❓ دقة منخفضة – يُفضل مراجعة طبيبك لهذه الوجبة"


# وظيفة مساعدة سريعة
def quick_confidence(extraction: Dict, foods: list) -> float:
    scorer = ConfidenceScorer()
    ext_score = scorer.score_extraction(extraction)
    calc_scores = []
    for food in foods:
        calc_scores.append(scorer.score_calculation(food.get("name", ""), food.get("quantity", 1), "piece"))
    return scorer.get_final_confidence(ext_score, calc_scores)