# app/doctor_dashboard.py - لوحة تحكم طبيب التغذية (نسخة مستقرة)
import yaml
import streamlit as st
import sqlite3
import json
import pandas as pd
from pathlib import Path
import sys
from datetime import datetime
import matplotlib.pyplot as plt
sys.path.insert(0, str(Path(__file__).parent.parent))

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
# تهيئة pagination للتدقيق
if "audit_page" not in st.session_state:
    st.session_state.audit_page = 1
if "audit_rows_per_page" not in st.session_state:
    st.session_state.audit_rows_per_page = 10
# ========== بيانات تسجيل الدخول ==========
DOCTOR_CREDENTIALS = {"dr_ahmed": "123456", "admin": "admin123"}

# ========== تهيئة الجلسة ==========
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.doctor_name = ""
    st.session_state.selected_patient = None
    st.session_state.page = "🏠 الرئيسية"
    st.session_state.min_confidence = 0.6
    st.session_state.doctor_display_name = "دكتور أحمد"


# ========== دوال مساعدة محسنة ==========
def get_all_patients():
    patients_root = Path("patients")
    if not patients_root.exists():
        return []
    patients = []
    for patient_dir in patients_root.iterdir():
        if patient_dir.is_dir() and patient_dir.name.startswith("patient_"):
            profile_path = patient_dir / "profile.json"
            if profile_path.exists():
                with open(profile_path, "r", encoding="utf-8") as f:
                    profile = json.load(f)
                    profile["patient_id"] = patient_dir.name
                    # محاولة قراءة الهدف اليومي من diet_plan.json
                    diet_path = patient_dir / "diet_plan.json"
                    if diet_path.exists():
                        with open(diet_path, "r", encoding="utf-8") as df:
                            diet = json.load(df)
                            profile["daily_calories_target"] = diet.get(
                                "daily_calories_target", 2500
                            )
                    else:
                        profile["daily_calories_target"] = 2500
                    patients.append(profile)
    return patients

def format_timestamp(timestamp_str):
    """تحويل timestamp من 2026-05-11T23:49:14.258330 إلى 2026-05-11 11:49 م"""
    try:
        from datetime import datetime
        # إزالة الجزء الميكروثانية
        if '.' in timestamp_str:
            timestamp_str = timestamp_str.split('.')[0]
        dt = datetime.fromisoformat(timestamp_str)
        
        # تحديد صيغة 12 ساعة مع صباح/مساء
        hour = dt.hour
        minute = dt.minute
        am_pm = "ص" if hour < 12 else "م"
        hour_12 = hour % 12
        if hour_12 == 0:
            hour_12 = 12
        
        return f"{dt.year}-{dt.month:02d}-{dt.day:02d} {hour_12:02d}:{minute:02d} {am_pm}"
    except:
        return timestamp_str

def get_food_log(patient_id: str) -> pd.DataFrame:
    db_path = Path("patients") / patient_id / "food_log.db"
    if not db_path.exists():
        return pd.DataFrame()
    conn = sqlite3.connect(str(db_path))
    try:
        # استعلام مرتب بترتيب زمني واضح، مع تحويل الوقت إلى نص readable
        df = pd.read_sql_query(
            "SELECT timestamp, food_text, calories, protein, carbs, fat FROM food_entries ORDER BY timestamp DESC LIMIT 100",
            conn,
        )
        if not df.empty:
            # تنسيق الطابع الزمني ليكون مقروءاً
            df["timestamp"] = pd.to_datetime(df["timestamp"]).dt.strftime(
                "%Y-%m-%d %H:%M"
            )
        return df
    except Exception as e:
        print("Error in get_food_log:", e)
        return pd.DataFrame()
    finally:
        conn.close()

def clean_reply(reply_text):
    """تنظيف الرد النهائي من \n والرموز غير الضرورية"""
    if not reply_text:
        return ""
    # استبدال \n بمسافة
    reply_text = reply_text.replace('\n', ' ')
    # إزالة علامات Markdown الزائدة
    reply_text = reply_text.replace('**', '')
    reply_text = reply_text.replace('⚠️', '⚠️ ')  # إضافة مسافة بعد الإيموجي
    # تقليص المسافات المتعددة
    import re
    reply_text = re.sub(r'\s+', ' ', reply_text)
    return reply_text.strip()
    
def get_conversations(patient_id: str) -> pd.DataFrame:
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
            df["timestamp"] = pd.to_datetime(df["timestamp"]).dt.strftime(
                "%Y-%m-%d %H:%M"
            )
        return df
    except:
        return pd.DataFrame()
    finally:
        conn.close()

def get_audit_logs() -> pd.DataFrame:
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
            # تنسيق التاريخ
            df['timestamp'] = df['timestamp'].apply(format_timestamp)
            # تنظيف الرد النهائي
            df['final_reply'] = df['final_reply'].apply(clean_reply)
        return df
    except:
        return pd.DataFrame()
    finally:
        conn.close()
        
def get_patient_versions(patient_id: str) -> dict:
    """
    تقرأ مجلد history/ للمريض وتعرض كل الإصدارات
    تعيد قاموساً يحتوي على:
    - weight_versions: قائمة بتغييرات الوزن
    - diet_versions: قائمة بتغييرات الخطة الغذائية
    - profile_versions: قائمة بتغييرات الملف الشخصي
    """
    import json
    from pathlib import Path
    import re
    
    history_path = Path("patients") / patient_id / "history"
    
    versions = {
        "weight_versions": [],
        "diet_versions": [],
        "profile_versions": []
    }
    
    if not history_path.exists():
        return versions
    
    for file_path in history_path.glob("*.json"):
        file_name = file_path.stem  # weight_v1, diet_v2, profile_v3
        
        # استخراج النوع ورقم الإصدار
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
    
    # ترتيب حسب رقم الإصدار (الأحدث أولاً)
    for key in versions:
        versions[key].sort(key=lambda x: x["version"], reverse=True)
    
    return versions
    # ========== دوال المعرفة (Knowledge Split) ==========



def load_yaml_file(file_path: str) -> dict:
    """قراءة ملف YAML وتحويله إلى قاموس Python"""
    from pathlib import Path
    path = Path(file_path)
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}

def save_yaml_file(file_path: str, data: dict):
    """حفظ قاموس Python إلى ملف YAML"""
    from pathlib import Path
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

def load_json_file(file_path: str) -> dict:
    """قراءة ملف JSON وتحويله إلى قاموس Python"""
    from pathlib import Path
    path = Path(file_path)
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_json_file(file_path: str, data: dict):
    """حفظ قاموس Python إلى ملف JSON"""
    from pathlib import Path
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def restore_version(patient_id: str, file_path: str, version_type: str):
    """
    استرجاع نسخة سابقة من ملف
    file_path: المسار الكامل للملف القديم
    version_type: weight / diet / profile
    """
    import json
    import shutil
    from pathlib import Path
    from datetime import datetime
    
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
    
    # استخراج البيانات الفعلية (حسب نوع الإصدار)
    if version_type == "weight":
        new_data = {"current_weight_kg": old_data.get("new_weight")}
        # نحتاج إلى دمج مع الملف الحالي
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
    """إعادة تشغيل محادثة مسجلة وعرض النتيجة"""
    from pathlib import Path
    import streamlit as st
    import sqlite3
    db_path = Path("logs/audit/audit.db")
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
        
        # هنا سنعيد تشغيل المحادثة
        # سنستخدم الـ Agent الأصلي لإعادة التنفيذ
        from main import NutritionAgent
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).parent))
        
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
        
def safe_display_table(df, columns_order=None):
    """عرض الجدول بطريقة آمنة دون pyarrow، مع تحكم في الأعمدة"""
    if df is None or df.empty:
        st.info("📭 لا توجد بيانات لعرضها.")
        return
    # ترتيب الأعمدة إذا تم تحديده
    if columns_order:
        df = df[[c for c in columns_order if c in df.columns]]
    # تنظيف أسماء الأعمدة للعرض
    column_names = {
        "timestamp": "التاريخ والوقت",
        "food_text": "الوجبة",
        "calories": "السعرات",
        "protein": "بروتين",
        "carbs": "كارب",
        "fat": "دهون",
        "user_message": "رسالة المريض",
        "assistant_reply": "رد المساعد",
        "patient_id": "رقم المريض",
        "user_input": "الإدخال",
        "final_reply": "الرد النهائي",
        "confidence": "الثقة",
    }
    df_display = df.copy()
    df_display.rename(columns=column_names, inplace=True)
    html = df_display.to_html(
        index=False, border=0, classes="dataframe", float_format="%.1f"
    )
    st.markdown(html, unsafe_allow_html=True)

def get_today_calories(patient_id: str) -> float:
    db_path = Path("patients") / patient_id / "food_log.db"
    if not db_path.exists():
        return 0.0
    conn = sqlite3.connect(str(db_path))
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COALESCE(SUM(calories), 0) FROM food_entries WHERE DATE(timestamp) = DATE('now')"
        )
        return float(cursor.fetchone()[0] or 0.0)
    except:
        # إذا فشل استعلام DATE، نجرب مقارنة نصية
        try:
            today_str = datetime.now().strftime("%Y-%m-%d")
            cursor.execute(
                "SELECT COALESCE(SUM(calories), 0) FROM food_entries WHERE timestamp LIKE ?",
                (today_str + "%",),
            )
            return float(cursor.fetchone()[0] or 0.0)
        except:
            return 0.0
    finally:
        conn.close()

def get_alerts_count(patients):
    """حساب عدد التنبيهات: وجبات منخفضة الثقة أو كلمات حرجة"""
    alerts = 0
    for p in patients:
        pid = p.get("patient_id")
        if not pid:
            continue
        # فحص سجل الوجبات للوجبات ذات الثقة المنخفضة (لو موجود عمود confidence)
        db_path = Path("patients") / pid / "food_log.db"
        if db_path.exists():
            conn = sqlite3.connect(str(db_path))
            try:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT COUNT(*) FROM food_entries WHERE confidence < 0.6"
                )
                alerts += cursor.fetchone()[0] or 0
            except:
                pass
            finally:
                conn.close()
        # فحص المحادثات للكلمات الحرجة (يمكن لاحقاً)
    return alerts

def get_avg_compliance(patients):
    """متوسط الالتزام بناءً على نسبة السعرات المستهلكة إلى المستهدفة لآخر 7 أيام"""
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

# ========== واجهة تسجيل الدخول ==========
if not st.session_state.logged_in:
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown(
            "<div style='text-align: center; padding: 3rem;'><h1>🥗 Carelytic</h1><p style='color: #666;'>نظام الذكاء الاصطناعي لطبيب التغذية</p></div>",
            unsafe_allow_html=True,
        )
        with st.container():
            st.markdown("### 🔐 تسجيل الدخول")
            username = st.text_input(
                "اسم المستخدم", placeholder="dr_ahmed", key="login_user"
            )
            password = st.text_input(
                "كلمة المرور", type="password", placeholder="••••••", key="login_pass"
            )
            col_a, col_b, col_c = st.columns([1, 2, 1])
            with col_b:
                if st.button("🚀 دخول", use_container_width=True):
                    if (
                        username in DOCTOR_CREDENTIALS
                        and DOCTOR_CREDENTIALS[username] == password
                    ):
                        st.session_state.logged_in = True
                        st.session_state.doctor_name = username
                        st.rerun()
                    else:
                        st.error("❌ اسم المستخدم أو كلمة المرور غير صحيحة")
    st.stop()

# ========== القائمة الجانبية ==========
with st.sidebar:
    st.markdown(
        f"<div style='text-align: center; padding: 1rem;'><h2>🥗 Carelytic</h2><p style='color: #aaa;'>مرحباً د. {st.session_state.doctor_name}</p><hr></div>",
        unsafe_allow_html=True,
    )
    pages = {
        "🏠 الرئيسية": "📊 نظرة عامة",
        "👥 المرضى": "📋 إدارة الحالات",
        "🍽️ سجل الوجبات": "📅 متابعة الوجبات",
        "💬 المحادثات": "🗣️ سجل التفاعلات",
        "📜 سجل التدقيق": "🔍 Audit Log",
        "📦 الإصدارات": "⏱️ تاريخ التغييرات",
        "🧠 المعرفة": "📚 مصادر المعرفة",
        "⚙️ الإعدادات": "🛠️ إعدادات",
    }
    selected_page = st.radio(
        "القائمة",
        list(pages.keys()),
        index=list(pages.keys()).index(st.session_state.page)
        if st.session_state.page in pages
        else 0,
    )
    st.session_state.page = selected_page
    st.markdown("---")
    st.caption(f"🕐 آخر دخول: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    if st.button("🚪 تسجيل خروج", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()

patients = get_all_patients()

# ========== الصفحة 1: الرئيسية ==========
if selected_page == "🏠 الرئيسية":
    total_patients = len(patients)
    total_calories_today = sum(
        get_today_calories(p.get("patient_id", "")) for p in patients
    )
    alerts = get_alerts_count(patients)
    avg_compliance = get_avg_compliance(patients)

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(
            f"<div class='metric-card'><h3>👥</h3><h2>{total_patients}</h2><p>إجمالي المرضى</p></div>",
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            f"<div class='metric-card' style='background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);'><h3>🔥</h3><h2>{int(total_calories_today)}</h2><p>سعرة اليوم (الكل)</p></div>",
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            f"<div class='warning-card'><h3>⚠️</h3><h2>{alerts}</h2><p>تنبيهات نشطة</p></div>",
            unsafe_allow_html=True,
        )
    with col4:
        st.markdown(
            f"<div class='success-card'><h3>✅</h3><h2>{avg_compliance}%</h2><p>متوسط الالتزام</p></div>",
            unsafe_allow_html=True,
        )

    st.markdown("---")
    st.markdown("### 🩺 نشاط المرضى")
    for patient in patients[:5]:
        pid = patient.get("patient_id")
        name = patient.get("name", "غير معروف")
        current = patient.get("current_weight_kg", 0)
        target = patient.get("target_weight_kg", 0)
        today_cals = get_today_calories(pid)
        target_cals = patient.get("daily_calories_target", 2500)
        progress = (
            min(int((today_cals / target_cals) * 100), 100) if target_cals > 0 else 0
        )
        st.markdown(
            f"""
        <div class="patient-card">
            <div style="display: flex; justify-content: space-between;">
                <div><strong>{name}</strong> <span style="color:#666;">({pid})</span><br>🎯 {current}kg → {target}kg</div>
                <div style="text-align:right;">
                    <span style="font-size:1.2rem;">{int(today_cals)}</span> <span style="color:#666;">/{target_cals}</span>
                    <div style="background:#e0e0e0; border-radius:10px; width:150px; height:8px; margin-top:5px;">
                        <div style="background:#667eea; width:{progress}%; height:8px; border-radius:10px;"></div>
                    </div>
                </div>
            </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

# ========== الصفحة 2: المرضى ==========
elif selected_page == "👥 المرضى":
    st.markdown("## 👥 إدارة المرضى")
    if not patients:
        st.info("ℹ️ لا يوجد مرضى مسجلين بعد.")
    else:
        for patient in patients:
            with st.expander(f"🩺 {patient.get('name', 'غير معروف')}"):
                col1, col2 = st.columns(2)
                with col1:
                    st.metric(
                        "الوزن الحالي", f"{patient.get('current_weight_kg', 0)} kg"
                    )
                    st.metric(
                        "الوزن المستهدف", f"{patient.get('target_weight_kg', 0)} kg"
                    )
                with col2:
                    st.metric("العمر", f"{patient.get('age', 0)} سنة")
                    st.metric("مؤشر كتلة الجسم", f"{patient.get('bmi', 0)}")
                if st.button(f"📊 عرض الوجبات", key=f"view_{patient['patient_id']}"):
                    st.session_state.selected_patient = patient["patient_id"]
                    st.session_state.page = "🍽️ سجل الوجبات"
                    st.rerun()
# ========== الصفحة 3: سجل الوجبات (محسنة) ==========
elif selected_page == "🍽️ سجل الوجبات":
    st.markdown("## 🍽️ سجل الوجبات")
    
    if not patients:
        st.warning("لا يوجد مرضى مسجلين")
    else:
        selected = st.selectbox(
            "اختر المريض",
            options=[p["patient_id"] for p in patients],
            format_func=lambda x: next(
                (p.get("name") for p in patients if p["patient_id"] == x), x
            ),
        )
        
        df = get_food_log(selected)
        
        if not df.empty:
            safe_display_table(
                df,
                columns_order=[
                    "timestamp",
                    "food_text",
                    "calories",
                    "protein",
                    "carbs",
                    "fat",
                ],
            )
            
            if "calories" in df.columns and len(df) > 0:
                st.subheader("📈 تطور السعرات")
                
                # تجهيز البيانات للرسم
                chart_df = df.copy()
                chart_df["timestamp"] = pd.to_datetime(chart_df["timestamp"], errors="coerce")
                chart_df = chart_df.dropna(subset=["timestamp"])
                chart_df = chart_df.sort_values("timestamp")
                
                if len(chart_df) > 1:
                    import matplotlib.pyplot as plt
                    
                    fig, ax = plt.subplots(figsize=(10, 4))
                    ax.plot(chart_df['timestamp'], chart_df['calories'], marker='o', linestyle='-', color='#667eea')
                    ax.set_xlabel('الوقت', fontsize=10)
                    ax.set_ylabel('السعرات', fontsize=10)
                    ax.set_title('تطور السعرات اليومية', fontsize=12)
                    plt.xticks(rotation=45, ha='right')
                    plt.tight_layout()
                    st.pyplot(fig)
                else:
                    st.info("💡 أضف وجبة أخرى لتفعيل الرسم البياني.")
        else:
            st.info(f"📭 لا توجد وجبات مسجلة للمريض {selected}.")
# ========== الصفحة 4: المحادثات ==========
elif selected_page == "💬 المحادثات":
    st.markdown("## 💬 سجل المحادثات")
    if not patients:
        st.warning("لا يوجد مرضى")
    else:
        selected = st.selectbox(
            "اختر المريض",
            options=[p["patient_id"] for p in patients],
            format_func=lambda x: next(
                (p.get("name") for p in patients if p["patient_id"] == x), x
            ),
        )
        df = get_conversations(selected)
        if not df.empty:
            for _, row in df.iterrows():
                with st.chat_message("user"):
                    st.write(row["user_message"])
                with st.chat_message("assistant"):
                    st.write(row["assistant_reply"])
                st.caption(f"🕐 {row['timestamp']}")
                st.divider()
        else:
            st.info("💬 لا توجد محادثات بعد.")

# ========== الصفحة 5: التدقيق =========
elif selected_page == "📜 سجل التدقيق":
    st.markdown("## 📜 سجل التدقيق")
    
    df = get_audit_logs()
    
    if not df.empty:
        # ========== إعدادات العرض ==========
        total_rows = len(df)
        rows_per_page = st.session_state.audit_rows_per_page
        total_pages = (total_rows + rows_per_page - 1) // rows_per_page
        
        # ========== أزرار التنقل ==========
        col1, col2, col3, col4, col5 = st.columns([1, 1, 2, 1, 1])
        
        with col1:
            if st.button("⏮️ الأولى", disabled=(st.session_state.audit_page <= 1)):
                st.session_state.audit_page = 1
                st.rerun()
        
        with col2:
            if st.button("◀️ السابقة", disabled=(st.session_state.audit_page <= 1)):
                st.session_state.audit_page -= 1
                st.rerun()
        
        with col3:
            st.markdown(
                f"<div style='text-align: center;'>الصفحة {st.session_state.audit_page} من {total_pages} (إجمالي {total_rows} سجل)</div>",
                unsafe_allow_html=True
            )
        
        with col4:
            if st.button("التالي ▶️", disabled=(st.session_state.audit_page >= total_pages)):
                st.session_state.audit_page += 1
                st.rerun()
        
        with col5:
            if st.button("⏭️ الأخيرة", disabled=(st.session_state.audit_page >= total_pages)):
                st.session_state.audit_page = total_pages
                st.rerun()
        
        # ========== عرض الصفحة الحالية من الجدول ==========
        start_idx = (st.session_state.audit_page - 1) * rows_per_page
        end_idx = start_idx + rows_per_page
        df_page = df.iloc[start_idx:end_idx]
        
        # عرض الجدول
        safe_display_table(df_page)
        
        # ========== اختيار عدد الصفوف لكل صفحة ==========
        col1, col2 = st.columns([3, 1])
        with col2:
            new_rows_per_page = st.selectbox(
                "عدد الصفوف لكل صفحة",
                options=[5, 10, 20, 50],
                index=[5, 10, 20, 50].index(st.session_state.audit_rows_per_page)
            )
            if new_rows_per_page != st.session_state.audit_rows_per_page:
                st.session_state.audit_rows_per_page = new_rows_per_page
                st.session_state.audit_page = 1
                st.rerun()
        
        st.markdown("---")
        st.markdown("### 🔁 إعادة تشغيل محادثة")
        
        # ========== قائمة منسدلة لاختيار السجل (من الصفحة الحالية فقط) ==========
        audit_options = {}
        for _, row in df_page.iterrows():
            # استخدام الرقم التسلسلي (وليس id الأصلي) للاختيار
            row_num = row.get('رقم', '?')
            display_text = f"[{row_num}] {row['timestamp']} - {row['patient_id']}: {str(row['user_input'])[:50]}..."
            # نحتاج إلى id الأصلي من قاعدة البيانات، نجده في العمود 'id'
            original_id = row['id'] if 'id' in row else None
            if original_id:
                audit_options[display_text] = original_id
        
        if audit_options:
            selected_audit = st.selectbox(
                "اختر سجل التدقيق لإعادة تشغيله",
                options=list(audit_options.keys()),
                key="replay_select"
            )
            
            col1, col2 = st.columns([1, 3])
            with col1:
                if st.button("▶️ إعادة تشغيل", key="replay_btn", use_container_width=True):
                    if selected_audit:
                        audit_id = audit_options[selected_audit]
                        with st.spinner("جاري إعادة تشغيل المحادثة..."):
                            result = replay_audit(audit_id)
                            if result:
                                st.session_state.replay_result = result
                                st.rerun()
            
            # عرض نتيجة إعادة التشغيل
            if "replay_result" in st.session_state:
                result = st.session_state.replay_result
                st.markdown("### 📊 نتيجة إعادة التشغيل")
                
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("**📝 الإدخال الأصلي:**")
                    st.info(result['user_input'])
                
                with col2:
                    st.markdown("**🤖 الرد الجديد:**")
                    st.success(result['new_reply'])
                
                if st.button("🗑️ إخفاء النتيجة"):
                    del st.session_state.replay_result
                    st.rerun()
        else:
            st.info("لا توجد سجلات في هذه الصفحة")
    else:
        st.info("📭 لا توجد سجلات تدقيق بعد.")

# ========== الصفحة 6: الإعدادات (مع حفظ) ==========
elif selected_page == "⚙️ الإعدادات":
    st.markdown("## ⚙️ إعدادات النظام")
    col1, col2 = st.columns(2)
    with col1:
        min_conf = st.slider(
            "الحد الأدنى للثقة", 0.0, 1.0, st.session_state.min_confidence, 0.05
        )
        st.session_state.min_confidence = min_conf
    with col2:
        doc_name = st.text_input(
            "اسم الطبيب المعروض", value=st.session_state.doctor_display_name
        )
        st.session_state.doctor_display_name = doc_name
    if st.button("💾 حفظ الإعدادات", use_container_width=True):
        st.success("✅ تم حفظ الإعدادات (ستطبق عند إعادة التشغيل)")

elif selected_page == "📦 الإصدارات":
    st.markdown("## 📦 تاريخ الإصدارات (Versioning)")
    st.markdown("هنا يمكنك رؤية جميع التغييرات السابقة واسترجاع أي نسخة.")
    
    patients = get_all_patients()
    
    if not patients:
        st.warning("لا يوجد مرضى مسجلين")
    else:
        # اختيار المريض
        selected_patient = st.selectbox(
            "اختر المريض",
            options=[p["patient_id"] for p in patients],
            format_func=lambda x: next((p.get("name") for p in patients if p["patient_id"] == x), x)
        )
        
        # جلب الإصدارات
        versions = get_patient_versions(selected_patient)
        
        # إنشاء علامات تبويب
        tab1, tab2, tab3 = st.tabs(["⚖️ تغييرات الوزن", "🍽️ تغييرات الخطة الغذائية", "👤 تغييرات الملف الشخصي"])
        
        # ========== تبويب 1: تغييرات الوزن ==========
        with tab1:
            if versions["weight_versions"]:
                for v in versions["weight_versions"]:
                    with st.container():
                        col1, col2, col3, col4 = st.columns([2, 2, 2, 1])
                        with col1:
                            st.markdown(f"**الإصدار {v['version']}**")
                        with col2:
                            st.markdown(f"📅 {v.get('timestamp', 'غير معروف')}")
                        with col3:
                            st.markdown(f"⚖️ {v['old_weight']}kg → {v['new_weight']}kg")
                        with col4:
                            if st.button(f"🔄 استرجاع", key=f"restore_weight_{v['version']}"):
                                result, msg = restore_version(selected_patient, v['file_path'], "weight")
                                if result:
                                    st.success(msg)
                                    st.rerun()
                                else:
                                    st.error(msg)
                        st.divider()
            else:
                st.info("📭 لا توجد إصدارات سابقة للوزن")
        
        # ========== تبويب 2: تغييرات الخطة الغذائية ==========
        with tab2:
            if versions["diet_versions"]:
                for v in versions["diet_versions"]:
                    with st.container():
                        col1, col2, col3, col4 = st.columns([2, 2, 2, 1])
                        with col1:
                            st.markdown(f"**الإصدار {v['version']}**")
                        with col2:
                            st.markdown(f"📅 {v.get('timestamp', 'غير معروف')}")
                        with col3:
                            # عرض ملخص التغيير
                            old_cals = v.get('old_plan', {}).get('daily_calories', '?')
                            new_cals = v.get('new_plan', {}).get('daily_calories', '?')
                            st.markdown(f"🍽️ {old_cals} → {new_cals} سعرة")
                        with col4:
                            if st.button(f"🔄 استرجاع", key=f"restore_diet_{v['version']}"):
                                result, msg = restore_version(selected_patient, v['file_path'], "diet")
                                if result:
                                    st.success(msg)
                                    st.rerun()
                                else:
                                    st.error(msg)
                        st.divider()
            else:
                st.info("📭 لا توجد إصدارات سابقة للخطة الغذائية")
        
        # ========== تبويب 3: تغييرات الملف الشخصي ==========
        with tab3:
            if versions["profile_versions"]:
                for v in versions["profile_versions"]:
                    with st.container():
                        col1, col2, col3, col4 = st.columns([2, 2, 2, 1])
                        with col1:
                            st.markdown(f"**الإصدار {v['version']}**")
                        with col2:
                            st.markdown(f"📅 {v.get('timestamp', 'غير معروف')}")
                        with col3:
                            old_weight = v.get('old_profile', {}).get('weight', '?')
                            new_weight = v.get('new_profile', {}).get('weight', '?')
                            st.markdown(f"👤 {old_weight}kg → {new_weight}kg")
                        with col4:
                            if st.button(f"🔄 استرجاع", key=f"restore_profile_{v['version']}"):
                                result, msg = restore_version(selected_patient, v['file_path'], "profile")
                                if result:
                                    st.success(msg)
                                    st.rerun()
                                else:
                                    st.error(msg)
                        st.divider()
            else:
                st.info("📭 لا توجد إصدارات سابقة للملف الشخصي")
            
# ========== صفحة المعرفة (Knowledge Split) ==========
elif selected_page == "🧠 المعرفة":
    st.markdown("## 🧠 قاعدة المعرفة (Knowledge Base)")
    st.markdown("هنا يمكنك الاطلاع على مصادر المعرفة التي يعتمد عليها النظام وتعديلها.")
    
    # إنشاء ثلاث علامات تبويب
    tab1, tab2, tab3 = st.tabs(["📚 المعرفة العامة", "👨‍⚕️ شخصية الطبيب", "🔐 صلاحيات الـ AI"])
    
    # ========== التبويب 1: المعرفة العامة (قراءة فقط) ==========
    with tab1:
        st.markdown("### 📚 المعرفة العامة (General Knowledge)")
        st.caption("هذه المعرفة مشتركة بين جميع الأطباء وتأتي من مصادر موثوقة مثل USDA.")
        
        general_knowledge = load_yaml_file("config/general_knowledge.yaml")
        
        if general_knowledge:
            # عرض قاعدة بيانات الأطعمة
            st.markdown("#### 🍎 سعرات الأطعمة الشائعة (لكل 100 جرام)")
            common_foods = general_knowledge.get("common_foods_kcal_per_100g", {})
            if common_foods:
                food_df = pd.DataFrame(list(common_foods.items()), columns=["الطعام", "سعرات لكل 100 جرام"])
                safe_display_table(food_df)
            else:
                st.info("لا توجد بيانات للأطعمة الشائعة")
            
            st.markdown("---")
            
            # عرض الإرشادات العامة
            st.markdown("#### 📋 الإرشادات الغذائية العامة")
            guidelines = general_knowledge.get("general_guidelines", [])
            for guideline in guidelines:
                st.markdown(f"- {guideline}")
            
            st.markdown("---")
            st.markdown("#### 🔬 صيغة حساب السعرات")
            formula = general_knowledge.get("calorie_formula", "Mifflin-St Jeor")
            st.info(f"**النظام يستخدم:** {formula}")
            
            st.caption("📌 ملاحظة: هذه المعرفة للاطلاع فقط ولا يمكن تعديلها من هنا.")
        else:
            st.warning("ملف general_knowledge.yaml غير موجود")
    
    # ========== التبويب 2: شخصية الطبيب (قابلة للتعديل) ==========
    with tab2:
        st.markdown("### 👨‍⚕️ شخصية الطبيب (Doctor Personality)")
        st.caption("هنا يمكنك تخصيص أسلوب الـ AI ليتناسب مع طريقتك في التعامل مع المرضى.")
        
        personality = load_yaml_file("config/doctor_personality.yaml")
        
        if personality:
            # استخدام form للتعديل
            with st.form(key="doctor_personality_form"):
                st.markdown("#### 🎭 أسلوب التواصل")
                
                # أسلوب التحية
                greeting = st.text_input(
                    "رسالة الترحيب",
                    value=personality.get("style", {}).get("greeting", "السلام عليكم")
                )
                
                # نبرة الصوت
                tone_options = ["مهذب", "رسمي", "ودود", "تشجيعي"]
                current_tone = personality.get("style", {}).get("tone", "مهذب")
                tone = st.selectbox("نبرة الصوت", options=tone_options, index=tone_options.index(current_tone) if current_tone in tone_options else 0)
                
                st.markdown("---")
                st.markdown("#### 🚫 القواعد الخاصة")
                
                # عرض القواعد الحالية
                rules = personality.get("rules", [])
                rules_text = ""
                for i, rule in enumerate(rules):
                    rules_text += f"{rule.get('name', 'قاعدة')}: {rule.get('condition', '')} → {rule.get('action', '')}\n"
                
                new_rules = st.text_area(
                    "القواعد (سطر لكل قاعدة)",
                    value=rules_text,
                    height=150,
                    help="صيغة كل قاعدة: الاسم: الشرط → الإجراء"
                )
                
                st.markdown("---")
                st.markdown("#### 🍽️ الأطعمة الممنوعة والمشجعة")
                
                forbidden = ", ".join(personality.get("doctor_forbidden_foods", []))
                forbidden_input = st.text_input("أطعمة ممنوعة (افصل بينها بفاصلة)", value=forbidden)
                
                encouraged = ", ".join(personality.get("doctor_encouraged_foods", []))
                encouraged_input = st.text_input("أطعمة مشجعة (افصل بينها بفاصلة)", value=encouraged)
                
                # زر الحفظ
                submitted = st.form_submit_button("💾 حفظ التغييرات", use_container_width=True)
                
                if submitted:
                    # بناء قاموس الشخصية الجديد
                    updated_personality = {
                        "doctor_id": personality.get("doctor_id", "dr_ahmed"),
                        "name": personality.get("name", "دكتور أحمد"),
                        "style": {
                            "greeting": greeting,
                            "tone": tone,
                            "use_emojis": True,
                            "max_message_length": 500
                        },
                        "rules": [],
                        "doctor_forbidden_foods": [f.strip() for f in forbidden_input.split(",") if f.strip()],
                        "doctor_encouraged_foods": [f.strip() for f in encouraged_input.split(",") if f.strip()]
                    }
                    
                    # معالجة القواعد المدخلة
                    for line in new_rules.strip().split("\n"):
                        if ":" in line and "→" in line:
                            parts = line.split("→")
                            if len(parts) == 2:
                                name_condition = parts[0].split(":")
                                if len(name_condition) == 2:
                                    rule_name = name_condition[0].strip()
                                    condition = name_condition[1].strip()
                                    action = parts[1].strip()
                                    updated_personality["rules"].append({
                                        "name": rule_name,
                                        "condition": condition,
                                        "action": action
                                    })
                    
                    # حفظ الملف
                    save_yaml_file("config/doctor_personality.yaml", updated_personality)
                    st.success("✅ تم حفظ شخصية الطبيب بنجاح!")
                    st.rerun()
        else:
            st.warning("ملف doctor_personality.yaml غير موجود")
    
    # ========== التبويب 3: صلاحيات الـ AI (قابلة للتعديل) ==========
    with tab3:
        st.markdown("### 🔐 صلاحيات الـ AI (Permissions)")
        st.caption("هنا يمكنك تحديد ما يسمح للـ AI بفعله وما يحتاج إلى موافقتك.")
        
        permissions = load_json_file("config/doctor_permissions.json")
        
        if permissions:
            perms = permissions.get("permissions", {})
            
            with st.form(key="permissions_form"):
                st.markdown("#### ⚙️ إعدادات الصلاحيات")
                
                updated_perms = {}
                
                for action, config in perms.items():
                    col1, col2, col3 = st.columns([2, 1, 1])
                    with col1:
                        st.markdown(f"**{action}**")
                        st.caption(config.get("description", ""))
                    with col2:
                        allowed = st.checkbox(
                            "مسموح",
                            value=config.get("allowed", False),
                            key=f"allowed_{action}"
                        )
                    with col3:
                        requires_approval = st.checkbox(
                            "يحتاج موافقة",
                            value=config.get("requires_approval", False),
                            key=f"approval_{action}"
                        )
                    
                    updated_perms[action] = {
                        "allowed": allowed,
                        "requires_approval": requires_approval,
                        "description": config.get("description", "")
                    }
                    st.divider()
                
                submitted = st.form_submit_button("💾 حفظ الصلاحيات", use_container_width=True)
                
                if submitted:
                    updated_permissions = {
                        "doctor_id": permissions.get("doctor_id", "dr_ahmed"),
                        "version": permissions.get("version", 1) + 1,
                        "permissions": updated_perms
                    }
                    save_json_file("config/doctor_permissions.json", updated_permissions)
                    st.success("✅ تم حفظ الصلاحيات بنجاح!")
                    st.rerun()
        else:
            st.warning("ملف doctor_permissions.json غير موجود")
st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: #888;'>🥗 Carelytic · نظام ذكاء اصطناعي لطبيب التغذية</div>",
    unsafe_allow_html=True,
)
