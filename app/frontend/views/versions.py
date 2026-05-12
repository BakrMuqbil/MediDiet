# app/frontend/pages/versions.py
import streamlit as st

def show(patients, get_patient_versions, restore_version):
    """صفحة الإصدارات - تاريخ التغييرات"""
    st.markdown("## 📦 تاريخ الإصدارات (Versioning)")
    st.markdown("هنا يمكنك رؤية جميع التغييرات السابقة واسترجاع أي نسخة.")
    
    if not patients:
        st.warning("لا يوجد مرضى مسجلين")
        return
    
    selected_patient = st.selectbox(
        "اختر المريض",
        options=[p["patient_id"] for p in patients],
        format_func=lambda x: next((p.get("name") for p in patients if p["patient_id"] == x), x)
    )
    
    versions = get_patient_versions(selected_patient)
    
    tab1, tab2, tab3 = st.tabs(["⚖️ تغييرات الوزن", "🍽️ تغييرات الخطة الغذائية", "👤 تغييرات الملف الشخصي"])
    
    # تبويب 1: تغييرات الوزن
    with tab1:
        if versions["weight_versions"]:
            for v in versions["weight_versions"]:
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
    
    # تبويب 2: تغييرات الخطة الغذائية
    with tab2:
        if versions["diet_versions"]:
            for v in versions["diet_versions"]:
                col1, col2, col3, col4 = st.columns([2, 2, 2, 1])
                with col1:
                    st.markdown(f"**الإصدار {v['version']}**")
                with col2:
                    st.markdown(f"📅 {v.get('timestamp', 'غير معروف')}")
                with col3:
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
    
    # تبويب 3: تغييرات الملف الشخصي
    with tab3:
        if versions["profile_versions"]:
            for v in versions["profile_versions"]:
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