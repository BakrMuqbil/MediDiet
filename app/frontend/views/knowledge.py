# app/frontend/pages/knowledge.py
import streamlit as st
import pandas as pd

def show(load_yaml_file, save_yaml_file, load_json_file, save_json_file, safe_display_table):
    """صفحة المعرفة - Knowledge Split"""
    st.markdown("## 🧠 قاعدة المعرفة (Knowledge Base)")
    st.markdown("هنا يمكنك الاطلاع على مصادر المعرفة التي يعتمد عليها النظام وتعديلها.")
    
    tab1, tab2, tab3 = st.tabs(["📚 المعرفة العامة", "👨‍⚕️ شخصية الطبيب", "🔐 صلاحيات الـ AI"])
    
    # ========== التبويب 1: المعرفة العامة ==========
    with tab1:
        st.markdown("### 📚 المعرفة العامة (General Knowledge)")
        st.caption("هذه المعرفة مشتركة بين جميع الأطباء وتأتي من مصادر موثوقة مثل USDA.")
        
        general_knowledge = load_yaml_file("config/general_knowledge.yaml")
        
        if general_knowledge:
            st.markdown("#### 🍎 سعرات الأطعمة الشائعة (لكل 100 جرام)")
            common_foods = general_knowledge.get("common_foods_kcal_per_100g", {})
            if common_foods:
                food_df = pd.DataFrame(list(common_foods.items()), columns=["الطعام", "سعرات لكل 100 جرام"])
                safe_display_table(food_df)
            else:
                st.info("لا توجد بيانات للأطعمة الشائعة")
            
            st.markdown("---")
            st.markdown("#### 📋 الإرشادات الغذائية العامة")
            for guideline in general_knowledge.get("general_guidelines", []):
                st.markdown(f"- {guideline}")
            
            st.markdown("---")
            st.markdown("#### 🔬 صيغة حساب السعرات")
            formula = general_knowledge.get("calorie_formula", "Mifflin-St Jeor")
            st.info(f"**النظام يستخدم:** {formula}")
            st.caption("📌 هذه المعرفة للاطلاع فقط ولا يمكن تعديلها من هنا.")
        else:
            st.warning("ملف general_knowledge.yaml غير موجود")
    
    # ========== التبويب 2: شخصية الطبيب ==========
    with tab2:
        st.markdown("### 👨‍⚕️ شخصية الطبيب (Doctor Personality)")
        st.caption("هنا يمكنك تخصيص أسلوب الـ AI ليتناسب مع طريقتك في التعامل مع المرضى.")
        
        personality = load_yaml_file("config/doctor_personality.yaml")
        
        if personality:
            with st.form(key="doctor_personality_form"):
                st.markdown("#### 🎭 أسلوب التواصل")
                greeting = st.text_input("رسالة الترحيب", value=personality.get("style", {}).get("greeting", "السلام عليكم"))
                
                tone_options = ["مهذب", "رسمي", "ودود", "تشجيعي"]
                current_tone = personality.get("style", {}).get("tone", "مهذب")
                tone = st.selectbox("نبرة الصوت", options=tone_options, index=tone_options.index(current_tone) if current_tone in tone_options else 0)
                
                st.markdown("---")
                st.markdown("#### 🚫 القواعد الخاصة")
                rules = personality.get("rules", [])
                rules_text = ""
                for rule in rules:
                    rules_text += f"{rule.get('name', 'قاعدة')}: {rule.get('condition', '')} → {rule.get('action', '')}\n"
                
                new_rules = st.text_area("القواعد (سطر لكل قاعدة)", value=rules_text, height=150,
                    help="صيغة كل قاعدة: الاسم: الشرط → الإجراء")
                
                st.markdown("---")
                st.markdown("#### 🍽️ الأطعمة الممنوعة والمشجعة")
                forbidden = ", ".join(personality.get("doctor_forbidden_foods", []))
                forbidden_input = st.text_input("أطعمة ممنوعة (افصل بينها بفاصلة)", value=forbidden)
                
                encouraged = ", ".join(personality.get("doctor_encouraged_foods", []))
                encouraged_input = st.text_input("أطعمة مشجعة (افصل بينها بفاصلة)", value=encouraged)
                
                if st.form_submit_button("💾 حفظ التغييرات", use_container_width=True):
                    updated_personality = {
                        "doctor_id": personality.get("doctor_id", "dr_ahmed"),
                        "name": personality.get("name", "دكتور أحمد"),
                        "style": {"greeting": greeting, "tone": tone, "use_emojis": True, "max_message_length": 500},
                        "rules": [],
                        "doctor_forbidden_foods": [f.strip() for f in forbidden_input.split(",") if f.strip()],
                        "doctor_encouraged_foods": [f.strip() for f in encouraged_input.split(",") if f.strip()]
                    }
                    
                    for line in new_rules.strip().split("\n"):
                        if ":" in line and "→" in line:
                            parts = line.split("→")
                            if len(parts) == 2:
                                name_condition = parts[0].split(":")
                                if len(name_condition) == 2:
                                    updated_personality["rules"].append({
                                        "name": name_condition[0].strip(),
                                        "condition": name_condition[1].strip(),
                                        "action": parts[1].strip()
                                    })
                    
                    save_yaml_file("config/doctor_personality.yaml", updated_personality)
                    st.success("✅ تم حفظ شخصية الطبيب بنجاح!")
                    st.rerun()
        else:
            st.warning("ملف doctor_personality.yaml غير موجود")
    
    # ========== التبويب 3: صلاحيات الـ AI ==========
    with tab3:
        st.markdown("### 🔐 صلاحيات الـ AI (Permissions)")
        st.caption("هنا يمكنك تحديد ما يسمح للـ AI بفعله وما يحتاج إلى موافقتك.")
        
        permissions = load_json_file("config/doctor_permissions.json")
        
        if permissions:
            perms = permissions.get("permissions", {})
            
            with st.form(key="permissions_form"):
                st.markdown("#### ⚙️ إعدادات الصلاحيات")
                updated_perms = {}
                
                for action, config in perms.items():
                    col1, col2, col3 = st.columns([2, 1, 1])
                    with col1:
                        st.markdown(f"**{action}**")
                        st.caption(config.get("description", ""))
                    with col2:
                        allowed = st.checkbox("مسموح", value=config.get("allowed", False), key=f"allowed_{action}")
                    with col3:
                        requires_approval = st.checkbox("يحتاج موافقة", value=config.get("requires_approval", False), key=f"approval_{action}")
                    
                    updated_perms[action] = {
                        "allowed": allowed,
                        "requires_approval": requires_approval,
                        "description": config.get("description", "")
                    }
                    st.divider()
                
                if st.form_submit_button("💾 حفظ الصلاحيات", use_container_width=True):
                    updated_permissions = {
                        "doctor_id": permissions.get("doctor_id", "dr_ahmed"),
                        "version": permissions.get("version", 1) + 1,
                        "permissions": updated_perms
                    }
                    save_json_file("config/doctor_permissions.json", updated_permissions)
                    st.success("✅ تم حفظ الصلاحيات بنجاح!")
                    st.rerun()
        else:
            st.warning("ملف doctor_permissions.json غير موجود")