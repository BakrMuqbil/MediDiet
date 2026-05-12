import os
import shutil
from pathlib import Path

def organize_project():
    # المسارات الرئيسية
    root_dir = Path(".")
    app_dir = root_dir / "app"
    
    # 1. تنظيف الـ pycache فوراً
    for pycache in root_dir.rglob("__pycache__"):
        shutil.rmtree(pycache)
        print(f"🧹 Removed: {pycache}")

    # خريطة النقل (من الـ root إلى المجلد الهدف داخل app)
    move_map = {
        # الملفات الجوهرية (Core)
        "llm_extractor.py": "core",
        "confidence_scorer.py": "core",
        "deterministic_calculator.py": "core",
        "explainability.py": "core",
        "patient_context.py": "core",
        "permission_layer.py": "core",
        "safety_escalation.py": "core",
        "audit_replay.py": "core",
        
        # الخدمات (Services)
        "agent_service.py": "services",
        "calculator_service.py": "services",
        "llm_service.py": "services",
        "memory_service.py": "services",
        "tools.py": "services",
        
        # الأدوات (Utils)
        "food_parser.py": "utils",
        "prompt_builder.py": "utils",
        "validators.py": "utils",
        
        # الموديلات (Models)
        "audit.py": "models",
    }

    # تنفيذ النقل
    for file_name, target_sub_dir in move_map.items():
        source = root_dir / file_name
        target = app_dir / target_sub_dir / file_name
        
        if source.exists():
            # تأكد من وجود المجلد الهدف
            target.parent.mkdir(parents=True, exist_ok=True)
            # نقل الملف (وتبديل الفارغ إذا وجد)
            shutil.move(str(source), str(target))
            print(f"✅ Moved: {file_name} -> app/{target_sub_dir}/")

    # 2. معالجة مجلد التكوين (Config)
    config_files = ["doctor_permissions.json", "doctor_personality.yaml", "general_knowledge.yaml"]
    config_dir = root_dir / "config"
    config_dir.mkdir(exist_ok=True)
    
    for cfg in config_files:
        src_cfg = root_dir / cfg
        if src_cfg.exists():
            shutil.move(str(src_cfg), str(config_dir / cfg))
            print(f"⚙️ Config Moved: {cfg} -> config/")

    # 3. نقل مجلد المرضى (Patients) ليكون خارج كود التطبيق
    if (root_dir / "patients").exists():
        print("📂 Patients data is already in root (Safe).")

    print("\n🚀 تم الانتهاء! هيكلية مشروعك الآن نظيفة واحترافية.")

if __name__ == "__main__":
    organize_project()
