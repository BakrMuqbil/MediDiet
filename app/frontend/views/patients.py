# app/frontend/pages/patients.py
import streamlit as st

def show(patients):
    """صفحة إدارة المرضى"""
    st.markdown("## 👥 إدارة المرضى")
    
    if not patients:
        st.info("ℹ️ لا يوجد مرضى مسجلين بعد.")
    else:
        for patient in patients:
            with st.expander(f"🩺 {patient.get('name', 'غير معروف')}"):
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("الوزن الحالي", f"{patient.get('current_weight_kg', 0)} kg")
                    st.metric("الوزن المستهدف", f"{patient.get('target_weight_kg', 0)} kg")
                with col2:
                    st.metric("العمر", f"{patient.get('age', 0)} سنة")
                    st.metric("مؤشر كتلة الجسم", f"{patient.get('bmi', 0)}")
                
                if st.button(f"📊 عرض الوجبات", key=f"view_{patient['patient_id']}"):
                    st.session_state.selected_patient = patient["patient_id"]
                    st.session_state.page = "🍽️ سجل الوجبات"
                    st.rerun()