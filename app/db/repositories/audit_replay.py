# core/audit_replay.py - تسجيل كل شيء لإعادة التشغيل والتدقيق

import json
import sqlite3
import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List
import uuid


class AuditReplaySystem:
    """
    يسجل كل تفاعل مع الـ AI بحيث يمكن إعادة تشغيله لاحقاً.
    هذا ضروري للتدقيق الطبي وتحسين النظام.
    """
    
    def __init__(self, db_path: str = "./logs/audit/audit.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
    
    def _init_db(self):
        """إنشاء جدول التدقيق إذا لم يكن موجوداً"""
        self.conn = sqlite3.connect(self.db_path)
        cursor = self.conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS audit_logs (
                id TEXT PRIMARY KEY,
                timestamp TEXT,
                patient_id TEXT,
                doctor_id TEXT,
                user_input TEXT,
                llm_raw_output TEXT,
                extraction_result TEXT,
                deterministic_result TEXT,
                confidence REAL,
                permission_check TEXT,
                escalation_check TEXT,
                rules_fired TEXT,
                final_reply TEXT,
                model_used TEXT,
                response_time_ms INTEGER,
                explanation TEXT
            )
        ''')
        self.conn.commit()
    
    def log(self, patient_id: str, user_input: str, 
            llm_raw: str, extraction: Dict, deterministic: Dict,
            confidence: float, permission: Dict, escalation: Dict,
            rules_fired: List[str], final_reply: str, 
            model: str, response_time_ms: int, explanation: Dict,
            doctor_id: str = "unknown") -> str:
        """
        تسجيل حدث كامل للتدقيق
        """
        audit_id = str(uuid.uuid4())[:8]
        timestamp = datetime.datetime.now().isoformat()
        
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO audit_logs (
                id, timestamp, patient_id, doctor_id, user_input,
                llm_raw_output, extraction_result, deterministic_result,
                confidence, permission_check, escalation_check,
                rules_fired, final_reply, model_used, response_time_ms, explanation
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            audit_id, timestamp, patient_id, doctor_id, user_input,
            json.dumps(llm_raw), json.dumps(extraction), json.dumps(deterministic),
            confidence, json.dumps(permission), json.dumps(escalation),
            json.dumps(rules_fired), final_reply, model, response_time_ms,
            json.dumps(explanation)
        ))
        self.conn.commit()
        
        return audit_id
    
    def replay(self, audit_id: str) -> Optional[Dict]:
        """
        إعادة تشغيل حدث مسجل (لمحاكاة أو تدقيق)
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM audit_logs WHERE id = ?", (audit_id,))
        row = cursor.fetchone()
        
        if not row:
            return None
        
        columns = [description[0] for description in cursor.description]
        result = dict(zip(columns, row))
        
        # إعادة تحويل JSONs المخزنة
        for key in ['llm_raw_output', 'extraction_result', 'deterministic_result',
                    'permission_check', 'escalation_check', 'rules_fired', 'explanation']:
            if key in result and result[key]:
                try:
                    result[key] = json.loads(result[key])
                except:
                    pass
        
        return result
    
    def get_patient_history(self, patient_id: str, limit: int = 50) -> List[Dict]:
        """
        جلب تاريخ التدقيق لمريض معين
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM audit_logs 
            WHERE patient_id = ? 
            ORDER BY timestamp DESC 
            LIMIT ?
        ''', (patient_id, limit))
        
        rows = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        
        results = []
        for row in rows:
            results.append(dict(zip(columns, row)))
        
        return results
    
    def search_by_rule(self, rule_name: str) -> List[Dict]:
        """
        البحث عن جميع الحالات التي تم فيها تفعيل قاعدة معينة
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM audit_logs 
            WHERE rules_fired LIKE ?
            ORDER BY timestamp DESC
        ''', (f'%{rule_name}%',))
        
        rows = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        
        results = []
        for row in rows:
            results.append(dict(zip(columns, row)))
        
        return results
    
    def close(self):
        self.conn.close()


# وظيفة مساعدة للاستخدام السريع
audit = AuditReplaySystem()