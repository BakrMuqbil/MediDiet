# core/patient_context.py - عزل بيانات المريض (100% isolation)

import json
import sqlite3
import os
from pathlib import Path
from typing import Dict, Any, List, Optional


class PatientContext:
    """
    يدير بيانات مريض واحد بتعزل تام.
    كل مريض له مجلده الخاص، ولا يمكن للـ AI رؤية أي مريض آخر.
    """
    
    def __init__(self, patient_id: str, patients_root: str = "./patients"):
        self.patient_id = patient_id
        self.patient_path = Path(patients_root) / patient_id
        
        if not self.patient_path.exists():
            raise FileNotFoundError(f"المريض {patient_id} غير موجود")
        
        self.profile = self._load_profile()
        self.diet_plan = self._load_diet_plan()
        
        # فتح قواعد البيانات الخاصة بهذا المريض فقط
        self._init_databases()
    
    def _load_profile(self) -> Dict[str, Any]:
        profile_path = self.patient_path / "profile.json"
        with open(profile_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _load_diet_plan(self) -> Dict[str, Any]:
        plan_path = self.patient_path / "diet_plan.json"
        with open(plan_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _init_databases(self):
        # قاعدة بيانات الوجبات
        self.food_log_conn = sqlite3.connect(self.patient_path / "food_log.db")
        self._create_food_log_table()
        
        # قاعدة بيانات المحادثات
        self.conversations_conn = sqlite3.connect(self.patient_path / "conversations.db")
        self._create_conversations_table()
    
    def _create_food_log_table(self):
        cursor = self.food_log_conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS food_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                food_text TEXT,
                extracted_food_json TEXT,
                calories INTEGER,
                protein REAL,
                carbs REAL,
                fat REAL,
                confidence REAL
            )
        ''')
        self.food_log_conn.commit()
    
    def _create_conversations_table(self):
        cursor = self.conversations_conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                user_message TEXT,
                assistant_reply TEXT,
                audit_id TEXT
            )
        ''')
        self.conversations_conn.commit()
    
    def get_current_weight(self) -> float:
        return self.profile.get("current_weight_kg", 0)
    
    def get_target_weight(self) -> float:
        return self.profile.get("target_weight_kg", 0)
    
    def update_weight(self, new_weight: float):
        """تحديث الوزن (يُحفظ في history للإصدارات)"""
        old_weight = self.profile["current_weight_kg"]
        self.profile["current_weight_kg"] = new_weight
        self.profile["updated_at"] = str(datetime.now())
        
        # حفظ النسخة القديمة في history
        import shutil
        history_path = self.patient_path / "history" / f"weight_v{self._get_next_version()}.json"
        with open(history_path, 'w') as f:
            json.dump({"old_weight": old_weight, "new_weight": new_weight}, f)
        
        self._save_profile()
    
    def _save_profile(self):
        profile_path = self.patient_path / "profile.json"
        with open(profile_path, 'w', encoding='utf-8') as f:
            json.dump(self.profile, f, indent=2, ensure_ascii=False)
    
    def _get_next_version(self) -> int:
        history_path = self.patient_path / "history"
        files = list(history_path.glob("weight_v*.json"))
        if not files:
            return 1
        versions = [int(f.stem.split('_v')[1]) for f in files]
        return max(versions) + 1
    
    def get_daily_calories_target(self) -> int:
        return self.diet_plan.get("daily_calories_target", 2000)
    
    def get_macros_target(self) -> Dict:
        return {
            "protein": self.diet_plan.get("protein_g", 0),
            "carbs": self.diet_plan.get("carbs_g", 0),
            "fat": self.diet_plan.get("fat_g", 0)
        }
    
    def add_food_entry(self, food_text: str, extracted: Dict, calories: float,
                       protein: float, carbs: float, fat: float, confidence: float):
        cursor = self.food_log_conn.cursor()
        cursor.execute('''
            INSERT INTO food_entries (food_text, extracted_food_json, calories, protein, carbs, fat, confidence)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (food_text, json.dumps(extracted), calories, protein, carbs, fat, confidence))
        self.food_log_conn.commit()
    
    def get_today_calories(self) -> float:
        """يجمع سعرات اليوم (يُحدد حسب منطقك)"""
        cursor = self.food_log_conn.cursor()
        cursor.execute('''
            SELECT SUM(calories) FROM food_entries
            WHERE DATE(timestamp) = DATE('now')
        ''')
        result = cursor.fetchone()[0]
        return result or 0
    
    def add_conversation(self, user_msg: str, assistant_reply: str, audit_id: str = ""):
        cursor = self.conversations_conn.cursor()
        cursor.execute('''
            INSERT INTO conversations (user_message, assistant_reply, audit_id)
            VALUES (?, ?, ?)
        ''', (user_msg, assistant_reply, audit_id))
        self.conversations_conn.commit()
    
    def close(self):
        self.food_log_conn.close()
        self.conversations_conn.close()


# لاستخدام المجلدات المتعددة (للمشروع 2)
def get_patient_context(patient_id: str, doctor_id: str, patients_root: str = "./patients") -> Optional[PatientContext]:
    """
    للطبيب: يتحقق من أن المريض يتبع هذا الطبيب قبل إعطاء السياق.
    """
    index_path = Path(patients_root) / "patients_index.json"
    if index_path.exists():
        with open(index_path, 'r') as f:
            index = json.load(f)
        if patient_id not in index.get(doctor_id, []):
            return None  # المريض ليس تحت إشراف هذا الطبيب
    
    return PatientContext(patient_id, patients_root)