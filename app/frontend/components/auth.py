# app/frontend/components/auth.py
import streamlit as st

DOCTOR_CREDENTIALS = {"dr_ahmed": "123456", "admin": "admin123"}

def init_session_state():
    """تهيئة متغيرات الجلسة"""
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False
        st.session_state.doctor_name = ""
        st.session_state.selected_patient = None
        st.session_state.page = "🏠 الرئيسية"
        st.session_state.min_confidence = 0.6
        st.session_state.doctor_display_name = "دكتور أحمد"
    if "audit_page" not in st.session_state:
        st.session_state.audit_page = 1
    if "audit_rows_per_page" not in st.session_state:
        st.session_state.audit_rows_per_page = 10

def show_login():
    """عرض واجهة تسجيل الدخول"""
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown(
            "<div style='text-align: center; padding: 3rem;'><h1>🥗 Carelytic</h1><p style='color: #666;'>نظام الذكاء الاصطناعي لطبيب التغذية</p></div>",
            unsafe_allow_html=True,
        )
        with st.container():
            st.markdown("### 🔐 تسجيل الدخول")
            username = st.text_input("اسم المستخدم", placeholder="dr_ahmed", key="login_user")
            password = st.text_input("كلمة المرور", type="password", placeholder="••••••", key="login_pass")
            col_a, col_b, col_c = st.columns([1, 2, 1])
            with col_b:
                if st.button("🚀 دخول", use_container_width=True):
                    if username in DOCTOR_CREDENTIALS and DOCTOR_CREDENTIALS[username] == password:
                        st.session_state.logged_in = True
                        st.session_state.doctor_name = username
                        st.rerun()
                    else:
                        st.error("❌ اسم المستخدم أو كلمة المرور غير صحيحة")
    return st.session_state.logged_in

def is_logged_in():
    return st.session_state.get("logged_in", False)

def logout():
    st.session_state.logged_in = False
    st.rerun()