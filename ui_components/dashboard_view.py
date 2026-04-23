import streamlit as st
import pandas as pd
import plotly.express as px
import os


def render_dashboard():
    if not st.session_state.report_path or not os.path.exists(st.session_state.report_path):
        st.error("⚠️ 数据文件不存在或路径丢失，请重新上传数据！")
        if st.button("🔙 返回上传页面"):
            st.session_state.app_state = "upload"
            st.rerun()
        return

    df = pd.read_excel(st.session_state.report_path)

    col_title, col_btn1, col_btn2 = st.columns([2, 1, 1])

    with col_title:
        st.markdown("# 🎯 体育机体智能诊断中心")

    with col_btn1:
        with open(st.session_state.report_path, "rb") as file:
            excel_data = file.read()
        st.download_button(
            label="⬇️ 下载完整 Excel",
            data=excel_data,
            file_name=os.path.basename(st.session_state.report_path),
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )

    with col_btn2:
        if st.button("❌ 关闭看板", use_container_width=True):
            st.session_state.app_state = "upload"
            st.rerun()

    st.divider()

    tab1, tab2 = st.tabs(["📊 班级体能全景图", "🎯 个体精准处方控制台"])

    with tab1:
        st.markdown("## 📊 班级体质健康概览")

        bmi_col = None
        for col in df.columns:
            if "BMI" in col and "等级" in col:
                bmi_col = col
                break

        run_cols = [c for c in df.columns if "米跑" in c and "等级" in c]

        total_count = len(df)

        bmi_warning_count = 0
        if bmi_col:
            bmi_warning_count = df[df[bmi_col].astype(str).str.contains("超重|肥胖", na=False)].shape[0]

        cardio_warning_count = 0
        if run_cols:
            mask = pd.Series([False] * len(df))
            for col in run_cols:
                mask = mask | df[col].astype(str).str.contains("不及格|不合格", na=False)
            cardio_warning_count = mask.sum()

        m1, m2, m3 = st.columns(3)
        with m1:
            st.metric(label="班级总人数", value=total_count)
        with m2:
            st.metric(label="BMI异常预警", value=bmi_warning_count, delta="超重/肥胖" if bmi_warning_count > 0 else "无异常")
        with m3:
            st.metric(label="心肺耐力警报", value=cardio_warning_count, delta="不及格" if cardio_warning_count > 0 else "正常")

        st.divider()

        st.markdown("### 🎯 教学实操：智能同质分组名单")

        def get_names_and_count(student_df):
            if "姓名" not in student_df.columns or student_df.empty:
                return "暂无学生", 0
            names = student_df["姓名"].dropna().tolist()
            if not names:
                return "暂无学生", 0
            return "、".join(names), len(names)

        pool = df.copy()

        bmi_col = None
        for col in df.columns:
            if "BMI" in col and "等级" in col:
                bmi_col = col
                break

        run_cols = [c for c in df.columns if "米跑" in c and "等级" in c]
        long_run_cols = [c for c in df.columns if ("1000米跑" in c or "800米跑" in c) and "等级" in c]
        jump_cols = [c for c in df.columns if "立定跳远" in c and "等级" in c]
        speed_cols = [c for c in df.columns if "50米跑" in c and "等级" in c]
        strength_cols = [c for c in df.columns if any(x in c for x in ["引体向上", "一分钟仰卧起坐"]) and "等级" in c]

        fat_cardio_mask = pd.Series([False] * len(pool))
        if bmi_col:
            fat_cardio_mask = fat_cardio_mask | pool[bmi_col].astype(str).str.contains("超重|肥胖", na=False)
        for col in run_cols:
            fat_cardio_mask = fat_cardio_mask | pool[col].astype(str).str.contains("不及格", na=False)
        fat_cardio_group = pool[fat_cardio_mask]
        fat_cardio_names, fat_cardio_count = get_names_and_count(fat_cardio_group)
        pool = pool[~fat_cardio_mask]

        strength_mask = pd.Series([False] * len(pool))
        for col in jump_cols:
            strength_mask = strength_mask | pool[col].astype(str).str.contains("不及格", na=False)
        for col in speed_cols:
            strength_mask = strength_mask | pool[col].astype(str).str.contains("不及格", na=False)
        for col in strength_cols:
            strength_mask = strength_mask | pool[col].astype(str).str.contains("不及格", na=False)
        strength_group = pool[strength_mask]
        strength_names, strength_count = get_names_and_count(strength_group)
        pool = pool[~strength_mask]

        elite_indices = []
        for idx, row in pool.iterrows():
            has_all_three = True
            all_good_excellent = True
            for lr_col in long_run_cols:
                val = str(row.get(lr_col, ""))
                if val == "nan" or pd.isna(row.get(lr_col)):
                    has_all_three = False
                    break
                if val not in ["良好", "优秀"]:
                    all_good_excellent = False
            if has_all_three and all_good_excellent:
                for jump_col in jump_cols:
                    val = str(row.get(jump_col, ""))
                    if val == "nan" or pd.isna(row.get(jump_col)):
                        has_all_three = False
                        break
                    if val not in ["良好", "优秀"]:
                        all_good_excellent = False
            if has_all_three and all_good_excellent:
                for speed_col in speed_cols:
                    val = str(row.get(speed_col, ""))
                    if val == "nan" or pd.isna(row.get(speed_col)):
                        has_all_three = False
                        break
                    if val not in ["良好", "优秀"]:
                        all_good_excellent = False
            if has_all_three and all_good_excellent:
                elite_indices.append(idx)
        elite_group = pool.loc[pool.index.isin(elite_indices)]
        elite_names, elite_count = get_names_and_count(elite_group)
        pool = pool[~pool.index.isin(elite_indices)]

        basic_group = pool
        basic_names, basic_count = get_names_and_count(basic_group)

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.error(f"**🔥 燃脂心肺组 ({fat_cardio_count}人)**\n\n{fat_cardio_names}")
        with c2:
            st.warning(f"**💥 力量爆发组 ({strength_count}人)**\n\n{strength_names}")
        with c3:
            st.success(f"**🏆 全能精英组 ({elite_count}人)**\n\n{elite_names}")
        with c4:
            st.info(f"**⚙️ 基础巩固组 ({basic_count}人)**\n\n{basic_names}")

        st.divider()

        st.markdown("### 📊 班级体质分布全景")

        chart_col, table_col = st.columns([1, 1])

        with chart_col:
            if bmi_col:
                bmi_counts = df[bmi_col].value_counts().reset_index()
                bmi_counts.columns = ["BMI等级", "人数"]
                fig = px.pie(bmi_counts, names="BMI等级", values="人数", title="BMI等级分布")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning("未找到BMI等级数据")

        with table_col:
            with st.expander("点击查看班级完整测试数据表"):
                st.dataframe(df, use_container_width=True, hide_index=True)

    with tab2:
        col_list, col_detail = st.columns([1, 4])

        with col_list:
            st.markdown("### 📋 学生名单")
            names = df["姓名"].tolist()
            with st.container(height=600, border=True):
                selected_name = st.radio(
                    "选择学生",
                    options=names,
                    label_visibility="collapsed"
                )

        with col_detail:
            row = df[df["姓名"] == selected_name].iloc[0]

            def safe_str(val):
                if pd.isna(val) or str(val).lower() == 'nan':
                    return '暂无数据'
                return str(val)

            st.markdown(f"**姓名**: {safe_str(row.get('姓名', ''))} &nbsp;|&nbsp; **性别**: {safe_str(row.get('性别', ''))} &nbsp;|&nbsp; **BMI**: {safe_str(row.get('BMI', ''))} ({safe_str(row.get('BMI_等级', ''))})")

            st.markdown("#### 📈 各项得分")

            all_items = ['1000米跑_得分', '800米跑_得分', '50米跑_得分', '立定跳远_得分', '坐位体前屈_得分', '引体向上_得分', '一分钟仰卧起坐_得分']
            valid_items = []
            for item in all_items:
                val = row.get(item, None)
                if pd.notna(val) and str(val).lower() != 'nan' and str(val) != '暂无数据':
                    valid_items.append(item)

            if valid_items:
                cols = st.columns(4)
                for idx, item in enumerate(valid_items):
                    col = cols[idx % 4]
                    with col:
                        label = item.replace('_得分', '')
                        score = safe_str(row.get(item, ''))
                        level = safe_str(row.get(item.replace('_得分', '_等级'), ''))
                        st.metric(label=label, value=score, delta=level)

            st.divider()

            report = safe_str(row.get('素质报告', ''))
            st.markdown("### 📋 综合素质报告（由AI生成）")
            st.markdown(report)

            homework = safe_str(row.get('家庭作业', ''))
            st.markdown("### 🏠 10分钟定制家庭作业（由AI生成）")
            if homework != '暂无数据':
                st.info(homework.replace('\\n', '\n\n'))
            else:
                st.warning(homework)

            safety = safe_str(row.get('安全提示', ''))
            st.markdown("### ⚠️ 运动医学安全警示（由AI生成）")
            if safety != '暂无数据':
                st.error(f"**{safety}**")
            else:
                st.warning(safety)

            teacher = safe_str(row.get('教师补充', ''))
            st.markdown("### 👨‍🏫 主教练补充（由AI生成）")
            if teacher != '暂无数据':
                st.success(f"> {teacher}")
            else:
                st.warning(teacher)