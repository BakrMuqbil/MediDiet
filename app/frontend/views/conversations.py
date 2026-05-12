# app/frontend/pages/conversations.py
import streamlit as st

def show(patients, get_conversations):
    """صفحة سجل المحادثات"""
    st.markdown("## 💬 سجل المحادثات")
    
    if not patients:
        st.warning("لا يوجد مرضى")
    else:
        selected = st.selectbox(
            "اختر المريض",
            options=[p["patient_id"] for p in patients],
            format_func=lambda x: next((p.get("name") for p in patients if p["patient_id"] == x), x),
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