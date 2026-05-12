# app/frontend/pages/audit.py
import streamlit as st

def show(df, safe_display_table, replay_audit):
    """صفحة سجل التدقيق مع إعادة التشغيل"""
    st.markdown("## 📜 سجل التدقيق")
    
    if df.empty:
        st.info("📭 لا توجد سجلات تدقيق بعد.")
        return
    
    # إعدادات العرض
    total_rows = len(df)
    rows_per_page = st.session_state.audit_rows_per_page
    total_pages = (total_rows + rows_per_page - 1) // rows_per_page
    
    # أزرار التنقل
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
    
    # عرض الصفحة الحالية
    start_idx = (st.session_state.audit_page - 1) * rows_per_page
    end_idx = start_idx + rows_per_page
    df_page = df.iloc[start_idx:end_idx]
    
    safe_display_table(df_page)
    
    # اختيار عدد الصفوف لكل صفحة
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
    
    # قائمة منسدلة لاختيار السجل
    audit_options = {}
    for _, row in df_page.iterrows():
        display_text = f"{row['timestamp']} - {row['patient_id']}: {str(row['user_input'])[:50]}..."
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