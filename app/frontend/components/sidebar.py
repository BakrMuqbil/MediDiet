# app/frontend/components/sidebar.py
import streamlit as st
from datetime import datetime

def show_sidebar():
    """عرض القائمة الجانبية"""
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
            index=list(pages.keys()).index(st.session_state.page) if st.session_state.page in pages else 0,
        )
        st.session_state.page = selected_page
        
        st.markdown("---")
        st.caption(f"🕐 آخر دخول: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        
        if st.button("🚪 تسجيل خروج", use_container_width=True):
            from app.frontend.components.auth import logout
            logout()
    
    return st.session_state.page