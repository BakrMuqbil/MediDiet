# app/frontend/components/tables.py
import streamlit as st
import pandas as pd

def safe_display_table(df, columns_order=None):
    """
    عرض الجدول بطريقة آمنة دون pyarrow، مع تحكم في الأعمدة
    """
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
    html = df_display.to_html(index=False, border=0, classes="dataframe", float_format="%.1f")
    st.markdown(html, unsafe_allow_html=True)