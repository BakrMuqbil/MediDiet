# create_test_versions.py - إنشاء بيانات تجريبية للإصدارات

import json
from pathlib import Path
from datetime import datetime

def create_test_versions(patient_id="patient_001"):
    """إنشاء ملفات إصدارات تجريبية للمريض"""
    
    history_path = Path("patients") / patient_id / "history"
    history_path.mkdir(parents=True, exist_ok=True)
    
    # ========== إصدارات الوزن ==========
    weight_versions = [
        {"version": 1, "old_weight": 45, "new_weight": 47, "timestamp": "2026-05-01"},
        {"version": 2, "old_weight": 47, "new_weight": 49, "timestamp": "2026-05-05"},
        {"version": 3, "old_weight": 49, "new_weight": 51, "timestamp": "2026-05-10"},
    ]
    
    for v in weight_versions:
        file_path = history_path / f"weight_v{v['version']}.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump({
                "old_weight": v["old_weight"],
                "new_weight": v["new_weight"],
                "timestamp": v["timestamp"]
            }, f, indent=2, ensure_ascii=False)
        print(f"✅ تم إنشاء: {file_path}")
    
    # ========== إصدارات الخطة الغذائية ==========
    diet_versions = [
        {
            "version": 1,
            "old_plan": {"daily_calories": 2300, "meals": 4},
            "new_plan": {"daily_calories": 2500, "meals": 5},
            "timestamp": "2026-05-01"
        },
        {
            "version": 2,
            "old_plan": {"daily_calories": 2500, "meals": 5},
            "new_plan": {"daily_calories": 2700, "meals": 5},
            "timestamp": "2026-05-08"
        },
    ]
    
    for v in diet_versions:
        file_path = history_path / f"diet_v{v['version']}.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump({
                "old_plan": v["old_plan"],
                "new_plan": v["new_plan"],
                "timestamp": v["timestamp"]
            }, f, indent=2, ensure_ascii=False)
        print(f"✅ تم إنشاء: {file_path}")
    
    # ========== إصدارات الملف الشخصي ==========
    profile_versions = [
        {
            "version": 1,
            "old_profile": {"weight": 45, "goal": "زيادة وزن"},
            "new_profile": {"weight": 47, "goal": "زيادة وزن"},
            "timestamp": "2026-05-03"
        },
        {
            "version": 2,
            "old_profile": {"weight": 47, "goal": "زيادة وزن"},
            "new_profile": {"weight": 51, "goal": "زيادة وزن + بناء عضلات"},
            "timestamp": "2026-05-10"
        },
    ]
    
    for v in profile_versions:
        file_path = history_path / f"profile_v{v['version']}.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump({
                "old_profile": v["old_profile"],
                "new_profile": v["new_profile"],
                "timestamp": v["timestamp"]
            }, f, indent=2, ensure_ascii=False)
        print(f"✅ تم إنشاء: {file_path}")
    
    print(f"\n🎉 اكتمل! تم إنشاء {len(weight_versions) + len(diet_versions) + len(profile_versions)} ملف إصدار")

if __name__ == "__main__":
    create_test_versions()