# app/frontend/doctor_dashboard.py - لوحة تحكم طبيب التغذية (نسخة معيارية)

import sys
from pathlib import Path

# إضافة مجلد المشروع الجذر إلى مسار Python


import streamlit as st

# استيراد المكونات المحلية (باستخدام المسار المطلق بعد إضافة الجذر)
from components.auth import init_session_state, show_login, is_logged_in
from components.sidebar import show_sidebar
from components.tables import safe_display_table

# استيراد دوال قاعدة البيانات
from utils.db_utils import (
    get_all_patients,
    get_food_log,
    get_conversations,
    get_audit_logs,
    get_today_calories,
    get_alerts_count,
    get_avg_compliance
)

# استيراد دوال الملفات
from utils.file_utils import (
    load_yaml_file,
    save_yaml_file,
    load_json_file,
    save_json_file
)

# استيراد دوال الإصدارات والتدقيق
from utils.version_utils import (
    get_patient_versions,
    restore_version,
    replay_audit
)

# استيراد صفحات الواجهة
from views import (
    home,
    patients,
    food_log,
    conversations,
    audit,
    versions,
    knowledge,
    settings
)
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))
# ========== إعدادات الصفحة ==========
st.set_page_config(
    page_title="Carelytic - لوحة تحكم طبيب التغذية",
    page_icon="🥗",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ========== CSS مخصص ==========
st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700&display=swap');
    html, body, [class*="css"] { font-family: 'Tajawal', sans-serif; }
    .metric-card { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 1.5rem; border-radius: 1rem; color: white; text-align: center; box-shadow: 0 10px 25px -5px rgba(0,0,0,0.1); margin-bottom: 1rem; }
    .warning-card { background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); padding: 1rem; border-radius: 1rem; color: white; margin-bottom: 1rem; }
    .success-card { background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%); padding: 1rem; border-radius: 1rem; color: white; margin-bottom: 1rem; }
    [data-testid="stSidebar"] { background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%); }
    [data-testid="stSidebar"] * { color: #eee !important; }
    .stButton > button { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border: none; border-radius: 0.5rem; font-weight: 500; transition: transform 0.2s; }
    .stButton > button:hover { transform: translateY(-2px); }
    .patient-card { background: white; border-radius: 1rem; padding: 1rem; margin-bottom: 1rem; border-right: 5px solid #667eea; box-shadow: 0 1px 3px rgba(0,0,0,0.1); transition: all 0.3s; }
    .patient-card:hover { transform: translateX(5px); box-shadow: 0 10px 15px -3px rgba(0,0,0,0.1); }
</style>
""",
    unsafe_allow_html=True,
)

# ========== تهيئة الجلسة ==========
init_session_state()

# ========== تسجيل الدخول ==========
if not is_logged_in():
    show_login()
    st.stop()

# ========== القائمة الجانبية ==========
selected_page = show_sidebar()

# ========== جلب بيانات المرضى ==========
patients_list = get_all_patients()

# ========== عرض الصفحة المحددة ==========
if selected_page == "🏠 الرئيسية":
    home.show(patients_list, get_today_calories, get_alerts_count, get_avg_compliance)

elif selected_page == "👥 المرضى":
    patients.show(patients_list)

elif selected_page == "🍽️ سجل الوجبات":
    food_log.show(patients_list, get_food_log, safe_display_table)

elif selected_page == "💬 المحادثات":
    conversations.show(patients_list, get_conversations)

elif selected_page == "📜 سجل التدقيق":
    df = get_audit_logs()
    audit.show(df, safe_display_table, replay_audit)

elif selected_page == "📦 الإصدارات":
    versions.show(patients_list, get_patient_versions, restore_version)

elif selected_page == "🧠 المعرفة":
    knowledge.show(load_yaml_file, save_yaml_file, load_json_file, save_json_file, safe_display_table)

elif selected_page == "⚙️ الإعدادات":
    settings.show()

# ========== تذييل الصفحة ==========
st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: #888;'>🥗 Carelytic · نظام ذكاء اصطناعي لطبيب التغذية</div>",
    unsafe_allow_html=True,
)