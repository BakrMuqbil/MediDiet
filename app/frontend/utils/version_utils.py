# app/frontend/utils/version_utils.py
import json
from pathlib import Path
from datetime import datetime
# app/frontend/utils/version_utils.py
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

def get_patient_versions(patient_id: str) -> dict:
    """قراءة جميع الإصدارات من مجلد history/"""
    history_path = Path("patients") / patient_id / "history"
    
    versions = {
        "weight_versions": [],
        "diet_versions": [],
        "profile_versions": []
    }
    
    if not history_path.exists():
        return versions
    
    for file_path in history_path.glob("*.json"):
        file_name = file_path.stem
        
        if file_name.startswith("weight_v"):
            version_num = int(file_name.split("_v")[1])
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            versions["weight_versions"].append({
                "version": version_num,
                "file_path": str(file_path),
                "old_weight": data.get("old_weight"),
                "new_weight": data.get("new_weight"),
                "timestamp": data.get("timestamp", "غير معروف")
            })
        
        elif file_name.startswith("diet_v"):
            version_num = int(file_name.split("_v")[1])
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            versions["diet_versions"].append({
                "version": version_num,
                "file_path": str(file_path),
                "old_plan": data.get("old_plan"),
                "new_plan": data.get("new_plan"),
                "timestamp": data.get("timestamp", "غير معروف")
            })
        
        elif file_name.startswith("profile_v"):
            version_num = int(file_name.split("_v")[1])
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            versions["profile_versions"].append({
                "version": version_num,
                "file_path": str(file_path),
                "old_profile": data.get("old_profile"),
                "new_profile": data.get("new_profile"),
                "timestamp": data.get("timestamp", "غير معروف")
            })
    
    for key in versions:
        versions[key].sort(key=lambda x: x["version"], reverse=True)
    
    return versions

def restore_version(patient_id: str, file_path: str, version_type: str):
    """استرجاع نسخة سابقة من ملف"""
    source_path = Path(file_path)
    if not source_path.exists():
        return False, "الملف غير موجود"
    
    # تحديد الملف الهدف
    if version_type == "weight":
        target_path = Path("patients") / patient_id / "profile.json"
    elif version_type == "diet":
        target_path = Path("patients") / patient_id / "diet_plan.json"
    elif version_type == "profile":
        target_path = Path("patients") / patient_id / "profile.json"
    else:
        return False, "نوع إصدار غير معروف"
    
    # قراءة البيانات من الملف القديم
    with open(source_path, "r", encoding="utf-8") as f:
        old_data = json.load(f)
    
    # استخراج البيانات الفعلية
    if version_type == "weight":
        new_data = {"current_weight_kg": old_data.get("new_weight")}
        if target_path.exists():
            with open(target_path, "r", encoding="utf-8") as f:
                current_profile = json.load(f)
            current_profile["current_weight_kg"] = old_data.get("new_weight")
            current_profile["updated_at"] = datetime.now().isoformat()
            new_data = current_profile
    
    elif version_type == "diet":
        new_data = old_data.get("new_plan", {})
    
    elif version_type == "profile":
        new_data = old_data.get("new_profile", {})
    
    # حفظ النسخة الحالية كإصدار جديد قبل الاسترجاع
    backup_path = Path("patients") / patient_id / "history" / f"{version_type}_v_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    if target_path.exists():
        with open(target_path, "r", encoding="utf-8") as f:
            current_data = json.load(f)
        with open(backup_path, "w", encoding="utf-8") as f:
            json.dump(current_data, f, indent=2, ensure_ascii=False)
    
    # استرجاع النسخة القديمة
    with open(target_path, "w", encoding="utf-8") as f:
        json.dump(new_data, f, indent=2, ensure_ascii=False)
    
    return True, f"تم استرجاع الإصدار بنجاح"

def replay_audit(audit_id: str):
    """إعادة تشغيل محادثة مسجلة"""
    import streamlit as st
    import sqlite3
    from pathlib import Path
    import sys
    
    # إضافة مسار المشروع الجذر
    project_root = Path(__file__).parent.parent.parent.parent
    sys.path.insert(0, str(project_root))
    
    db_path = project_root / "logs/audit/audit.db"
    if not db_path.exists():
        st.error("قاعدة بيانات التدقيق غير موجودة")
        return None
    
    conn = sqlite3.connect(str(db_path))
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT user_input, patient_id FROM audit_logs WHERE id = ?", (audit_id,))
        row = cursor.fetchone()
        if not row:
            st.error(f"لم يتم العثور على سجل بالمعرف {audit_id}")
            return None
        
        user_input, patient_id = row
        
        # استيراد NutritionAgent من الموقع الصحيح
        from main import NutritionAgent
        
        try:
            agent = NutritionAgent(patient_id)
            new_reply = agent.process_message(user_input)
            agent.close()
            return {
                "user_input": user_input,
                "patient_id": patient_id,
                "new_reply": new_reply
            }
        except Exception as e:
            st.error(f"خطأ في إعادة التشغيل: {e}")
            return None
    except Exception as e:
        st.error(f"خطأ في قاعدة البيانات: {e}")
        return None
    finally:
        conn.close()