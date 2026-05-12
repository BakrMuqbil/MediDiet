# core/llm_extractor.py - استخراج الطعام والكمية باستخدام OpenRouter

import json
import requests
import os
import re
from typing import Dict, Optional, List
from dotenv import load_dotenv

load_dotenv()


class LLMExtractor:
    """
    يستخدم OpenRouter (أو أي LLM) فقط لاستخراج أسماء الأطعمة والكميات من النص.
    لا يقوم بأي حسابات أو توصيات طبية.
    """
    
    def __init__(self):
        self.provider = os.getenv("LLM_PROVIDER", "openrouter")
        self.openrouter_url = os.getenv("OPENROUTER_URL", "https://openrouter.ai/api/v1/chat/completions")
        self.openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
        self.openrouter_model = os.getenv("OPENROUTER_MODEL", "google/gemini-2.0-flash-001")
        
        # إعدادات Ollama كاحتياطي
        self.ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
        self.ollama_model = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
    
    def extract_food(self, user_input: str) -> Dict:
        """
        يستخرج الطعام والكمية من النص ويعيد JSON منظم.
        
        مثال:
        المدخل: "أكلت 3 تمرات وموزة"
        المخرج: {"foods": [{"name": "تمر", "quantity": 3}, {"name": "موز", "quantity": 1}]}
        """
        cleaned_input = self._clean_input(user_input)
        
        # محاولة الاستخراج باستخدام LLM أولاً
        prompt = self._build_extraction_prompt(cleaned_input)
        
        if self.provider == "openrouter":
            result = self._call_openrouter(prompt)
        else:
            result = self._call_ollama(prompt)
        
        # التأكد من أن الكميات أرقام وليست None
        result = self._validate_quantities(result)
        
        # إذا فشل LLM أو أعاد نتائج فارغة، استخدم الاستخراج الاحتياطي
        if not result.get("foods") or len(result.get("foods", [])) == 0:
            result = self._fallback_extraction(cleaned_input)
        
        return result
    
    def _validate_quantities(self, result: Dict) -> Dict:
        """تأكد من أن جميع الكميات هي أرقام (وليس None أو نص)"""
        foods = result.get("foods", [])
        
        for i, food in enumerate(foods):
            qty = food.get("quantity")
            
            # إذا كانت الكمية None أو نص غير رقمي
            if qty is None:
                foods[i]["quantity"] = 1  # القيمة الافتراضية
            
            elif isinstance(qty, str):
                # حاول تحويل النص إلى رقم
                try:
                    numbers = re.findall(r'\d+', qty)
                    if numbers:
                        foods[i]["quantity"] = int(numbers[0])
                    else:
                        foods[i]["quantity"] = 1
                except:
                    foods[i]["quantity"] = 1
            
            elif isinstance(qty, (int, float)):
                # إذا كانت الكمية صفر أو سالبة
                if qty <= 0:
                    foods[i]["quantity"] = 1
        
        result["foods"] = foods
        return result
    
    def _clean_input(self, user_input: str) -> str:
        """إزالة بادئات مثل '🍽️ أنت:' من الإدخال"""
        # إزالة الكلمات المكررة
        if "أنت:" in user_input:
            parts = user_input.split("أنت:")
            if len(parts) > 1:
                user_input = parts[-1].strip()
        
        # إزالة الإيموجيات
        emoji_pattern = re.compile("["
                                   u"\U0001F600-\U0001F64F"
                                   u"\U0001F300-\U0001F5FF"
                                   u"\U0001F680-\U0001F6FF"
                                   u"\U0001F1E0-\U0001F1FF"
                                   u"\U00002702-\U000027B0"
                                   u"\U000024C2-\U0001F251"
                                   "]+", flags=re.UNICODE)
        cleaned = emoji_pattern.sub(r'', user_input)
        
        return cleaned.strip()
    
    def _build_extraction_prompt(self, user_input: str) -> str:
        return f"""أنت نظام استخراج بيانات فقط. لا تقدم نصائح ولا تحسب سعرات.

المهمة: استخرج الأطعمة والكميات من النص التالي.

أخرج فقط JSON بهذا التنسيق:
{{"foods": [{{"name": "اسم الطعام", "quantity": number}}]}}

إذا لم تعرف الكمية، استخدم 1.

النص: {user_input}

JSON فقط، لا شيء آخر:"""

    def _call_openrouter(self, prompt: str) -> Dict:
        """استدعاء OpenRouter API"""
        try:
            headers = {
                "Authorization": f"Bearer {self.openrouter_api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": self.openrouter_model,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "temperature": 0.1,
                "max_tokens": 500
            }
            
            response = requests.post(
                self.openrouter_url,
                headers=headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                raw_output = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                return self._parse_extraction(raw_output)
            else:
                return {"foods": [], "error": f"API error: {response.status_code}"}
                
        except Exception as e:
            return {"foods": [], "error": str(e)}
    
    def _call_ollama(self, prompt: str) -> Dict:
        """استدعاء Ollama المحلي (احتياطي)"""
        try:
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.ollama_model,
                    "prompt": prompt,
                    "stream": False
                },
                timeout=30
            )
            
            if response.status_code == 200:
                raw_output = response.json().get("response", "")
                return self._parse_extraction(raw_output)
            else:
                return {"foods": [], "error": f"Ollama error: {response.status_code}"}
                
        except Exception as e:
            return {"foods": [], "error": str(e)}
    
    def _parse_extraction(self, raw_output: str) -> Dict:
        """يحاول تحويل النص الخام إلى JSON"""
        try:
            start = raw_output.find('{')
            end = raw_output.rfind('}') + 1
            if start != -1 and end != 0:
                json_str = raw_output[start:end]
                return json.loads(json_str)
        except:
            pass
        
        return {"foods": []}
    
    def _fallback_extraction(self, text: str) -> Dict:
        """
        استخراج بسيط بدون LLM (احتياطي)
        هذه الوظيفة تُستخدم فقط إذا فشل LLM.
        """
        foods = []
        
        # قاموس الأطعمة الشائعة مع سعراتها التقريبية (للاستخدام الاحتياطي)
        common_foods = {
            "تمر": {"name": "تمر", "default_quantity": 3},
            "موز": {"name": "موز", "default_quantity": 1},
            "موزة": {"name": "موز", "default_quantity": 1},
            "تفاح": {"name": "تفاح", "default_quantity": 1},
            "تفاحة": {"name": "تفاح", "default_quantity": 1},
            "برتقال": {"name": "برتقال", "default_quantity": 1},
            "رز": {"name": "رز", "default_quantity": 1},
            "أرز": {"name": "رز", "default_quantity": 1},
            "دجاج": {"name": "دجاج", "default_quantity": 1},
            "بيض": {"name": "بيض", "default_quantity": 2},
            "بيضة": {"name": "بيض", "default_quantity": 1},
            "خبز": {"name": "خبز", "default_quantity": 1},
            "جبنة": {"name": "جبنة", "default_quantity": 1},
            "زبادي": {"name": "زبادي", "default_quantity": 1},
            "لوز": {"name": "لوز", "default_quantity": 10},
            "زيت": {"name": "زيت", "default_quantity": 1},
            "فول": {"name": "فول", "default_quantity": 1}
        }
        
        # البحث عن أرقام في النص
        numbers = re.findall(r'\d+', text)
        
        # البحث عن الأطعمة المذكورة
        for key, food_info in common_foods.items():
            if key in text.lower():
                quantity = int(numbers[0]) if numbers else food_info["default_quantity"]
                foods.append({"name": food_info["name"], "quantity": quantity})
        
        # إزالة المكررات (نفس الطعام مرتين)
        unique_foods = {}
        for food in foods:
            name = food["name"]
            if name not in unique_foods:
                unique_foods[name] = food
            else:
                # جمع الكميات إذا تكرر نفس الطعام
                unique_foods[name]["quantity"] += food["quantity"]
        
        return {"foods": list(unique_foods.values())}
    
    def extract_single_food(self, user_input: str) -> Optional[str]:
        """يستخرج اسم الطعام الأول فقط"""
        result = self.extract_food(user_input)
        foods = result.get("foods", [])
        if foods and len(foods) > 0:
            return foods[0].get("name")
        return None


# وظيفة مساعدة للاستخدام السريع
def quick_extract(text: str) -> Dict:
    extractor = LLMExtractor()
    return extractor.extract_food(text)