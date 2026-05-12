# app/frontend/pages/home.py
import streamlit as st

def show(patients, get_today_calories, get_alerts_count, get_avg_compliance):
    """الصفحة الرئيسية - نظرة عامة"""
    total_patients = len(patients)
    total_calories_today = sum(get_today_calories(p.get("patient_id", "")) for p in patients)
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
        progress = min(int((today_cals / target_cals) * 100), 100) if target_cals > 0 else 0
        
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