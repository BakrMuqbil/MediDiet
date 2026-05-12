# app/frontend/utils/db_utils.py
import sqlite3
import pandas as pd
from pathlib import Path
from datetime import datetime

def get_all_patients():
    """جلب جميع المرضى من مجلد patients/"""
    patients_root = Path("patients")
    if not patients_root.exists():
        return []
    patients = []
    for patient_dir in patients_root.iterdir():
        if patient_dir.is_dir() and patient_dir.name.startswith("patient_"):
            profile_path = patient_dir / "profile.json"
            if profile_path.exists():
                import json
                with open(profile_path, "r", encoding="utf-8") as f:
                    profile = json.load(f)
                    profile["patient_id"] = patient_dir.name
                    # قراءة الهدف اليومي من diet_plan.json
                    diet_path = patient_dir / "diet_plan.json"
                    if diet_path.exists():
                        with open(diet_path, "r", encoding="utf-8") as df:
                            diet = json.load(df)
                            profile["daily_calories_target"] = diet.get("daily_calories_target", 2500)
                    else:
                        profile["daily_calories_target"] = 2500
                    patients.append(profile)
    return patients

def get_food_log(patient_id: str) -> pd.DataFrame:
    """جلب سجل الوجبات لمريض معين"""
    db_path = Path("patients") / patient_id / "food_log.db"
    if not db_path.exists():
        return pd.DataFrame()
    conn = sqlite3.connect(str(db_path))
    try:
        df = pd.read_sql_query(
            "SELECT timestamp, food_text, calories, protein, carbs, fat FROM food_entries ORDER BY timestamp DESC LIMIT 100",
            conn,
        )
        if not df.empty:
            df["timestamp"] = pd.to_datetime(df["timestamp"]).dt.strftime("%Y-%m-%d %H:%M")
        return df
    except Exception as e:
        print("Error in get_food_log:", e)
        return pd.DataFrame()
    finally:
        conn.close()

def get_conversations(patient_id: str) -> pd.DataFrame:
    """جلب سجل المحادثات لمريض معين"""
    db_path = Path("patients") / patient_id / "conversations.db"
    if not db_path.exists():
        return pd.DataFrame()
    conn = sqlite3.connect(str(db_path))
    try:
        df = pd.read_sql_query(
            "SELECT timestamp, user_message, assistant_reply FROM conversations ORDER BY timestamp DESC LIMIT 50",
            conn,
        )
        if not df.empty:
            df["timestamp"] = pd.to_datetime(df["timestamp"]).dt.strftime("%Y-%m-%d %H:%M")
        return df
    except:
        return pd.DataFrame()
    finally:
        conn.close()

def get_audit_logs() -> pd.DataFrame:
    """جلب سجل التدقيق"""
    db_path = Path("logs/audit/audit.db")
    if not db_path.exists():
        return pd.DataFrame()
    conn = sqlite3.connect(str(db_path))
    try:
        df = pd.read_sql_query(
            "SELECT id, timestamp, patient_id, user_input, final_reply, confidence FROM audit_logs ORDER BY timestamp DESC LIMIT 100",
            conn,
        )
        if not df.empty:
            from app.frontend.utils.file_utils import format_timestamp, clean_reply
            df['timestamp'] = df['timestamp'].apply(format_timestamp)
            df['final_reply'] = df['final_reply'].apply(clean_reply)
        return df
    except:
        return pd.DataFrame()
    finally:
        conn.close()

def get_today_calories(patient_id: str) -> float:
    """حساب سعرات اليوم لمريض معين"""
    db_path = Path("patients") / patient_id / "food_log.db"
    if not db_path.exists():
        return 0.0
    conn = sqlite3.connect(str(db_path))
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT COALESCE(SUM(calories), 0) FROM food_entries WHERE DATE(timestamp) = DATE('now')")
        return float(cursor.fetchone()[0] or 0.0)
    except:
        try:
            today_str = datetime.now().strftime("%Y-%m-%d")
            cursor.execute("SELECT COALESCE(SUM(calories), 0) FROM food_entries WHERE timestamp LIKE ?", (today_str + "%",))
            return float(cursor.fetchone()[0] or 0.0)
        except:
            return 0.0
    finally:
        conn.close()

def get_alerts_count(patients):
    """حساب عدد التنبيهات"""
    alerts = 0
    for p in patients:
        pid = p.get("patient_id")
        if not pid:
            continue
        db_path = Path("patients") / pid / "food_log.db"
        if db_path.exists():
            conn = sqlite3.connect(str(db_path))
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM food_entries WHERE confidence < 0.6")
                alerts += cursor.fetchone()[0] or 0
            except:
                pass
            finally:
                conn.close()
    return alerts

def get_avg_compliance(patients):
    """حساب متوسط الالتزام"""
    if not patients:
        return 0
    total_ratio = 0
    count = 0
    for p in patients:
        pid = p.get("patient_id")
        target = p.get("daily_calories_target", 2500)
        if target == 0:
            continue
        today_cals = get_today_calories(pid)
        ratio = min(today_cals / target, 1.0)
        total_ratio += ratio
        count += 1
    return int((total_ratio / count) * 100) if count > 0 else 0