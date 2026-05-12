# app/frontend/pages/food_log.py
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

def show(patients, get_food_log, safe_display_table):
    """صفحة سجل الوجبات"""
    st.markdown("## 🍽️ سجل الوجبات")
    
    if not patients:
        st.warning("لا يوجد مرضى مسجلين")
    else:
        selected = st.selectbox(
            "اختر المريض",
            options=[p["patient_id"] for p in patients],
            format_func=lambda x: next((p.get("name") for p in patients if p["patient_id"] == x), x),
        )
        
        df = get_food_log(selected)
        
        if not df.empty:
            safe_display_table(
                df,
                columns_order=["timestamp", "food_text", "calories", "protein", "carbs", "fat"],
            )
            
            if "calories" in df.columns and len(df) > 0:
                st.subheader("📈 تطور السعرات")
                
                chart_df = df.copy()
                chart_df["timestamp"] = pd.to_datetime(chart_df["timestamp"], errors="coerce")
                chart_df = chart_df.dropna(subset=["timestamp"])
                chart_df = chart_df.sort_values("timestamp")
                
                if len(chart_df) > 1:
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