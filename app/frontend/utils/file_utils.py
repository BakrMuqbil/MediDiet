# app/frontend/utils/file_utils.py
import json
import yaml
from pathlib import Path

def format_timestamp(timestamp_str):
    """تحويل timestamp إلى صيغة مقروءة"""
    try:
        from datetime import datetime
        if '.' in timestamp_str:
            timestamp_str = timestamp_str.split('.')[0]
        dt = datetime.fromisoformat(timestamp_str)
        hour = dt.hour
        minute = dt.minute
        am_pm = "ص" if hour < 12 else "م"
        hour_12 = hour % 12
        if hour_12 == 0:
            hour_12 = 12
        return f"{dt.year}-{dt.month:02d}-{dt.day:02d} {hour_12:02d}:{minute:02d} {am_pm}"
    except:
        return timestamp_str

def clean_reply(reply_text):
    """تنظيف الرد النهائي"""
    if not reply_text:
        return ""
    import re
    reply_text = reply_text.replace('\n', ' ')
    reply_text = reply_text.replace('**', '')
    reply_text = reply_text.replace('⚠️', '⚠️ ')
    reply_text = re.sub(r'\s+', ' ', reply_text)
    return reply_text.strip()

def load_yaml_file(file_path: str) -> dict:
    """قراءة ملف YAML وتحويله إلى قاموس Python"""
    path = Path(file_path)
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}

def save_yaml_file(file_path: str, data: dict):
    """حفظ قاموس Python إلى ملف YAML"""
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

def load_json_file(file_path: str) -> dict:
    """قراءة ملف JSON وتحويله إلى قاموس Python"""
    path = Path(file_path)
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_json_file(file_path: str, data: dict):
    """حفظ قاموس Python إلى ملف JSON"""
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)