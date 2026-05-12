# app/frontend/pages/settings.py
import streamlit as st

def show():
    """صفحة الإعدادات"""
    st.markdown("## ⚙️ إعدادات النظام")
    
    col1, col2 = st.columns(2)
    with col1:
        min_conf = st.slider("الحد الأدنى للثقة", 0.0, 1.0, st.session_state.min_confidence, 0.05)
        st.session_state.min_confidence = min_conf
    with col2:
        doc_name = st.text_input("اسم الطبيب المعروض", value=st.session_state.doctor_display_name)
        st.session_state.doctor_display_name = doc_name
    
    if st.button("💾 حفظ الإعدادات", use_container_width=True):
        st.success("✅ تم حفظ الإعدادات (ستطبق عند إعادة التشغيل)")