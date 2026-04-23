import streamlit as st
import json
import os
import glob
import pandas as pd
from core_engine import run_pipeline


CONFIG_FILE = "config.json"


def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_config(api_key, base_url, model):
    config_data = {
        "api_key": api_key,
        "base_url": base_url,
        "model": model
    }
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config_data, f, ensure_ascii=False, indent=2)


def clear_api_key():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                config_data = json.load(f)
            config_data["api_key"] = ""
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(config_data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass


def clear_cache():
    deleted_files = []
    temp_data_path = "temp_data"

    if os.path.exists(temp_data_path):
        json_pattern = os.path.join(temp_data_path, "*.json")
        xlsx_pattern = os.path.join(temp_data_path, "*.xlsx")

        for pattern in [json_pattern, xlsx_pattern]:
            for file_path in glob.glob(pattern):
                try:
                    os.remove(file_path)
                    deleted_files.append(os.path.basename(file_path))
                except Exception:
                    pass

    return deleted_files


def render_upload_page():
    config = load_config()

    if "api_key_input" not in st.session_state:
        st.session_state.api_key_input = config.get("api_key", "")
    if "base_url_input" not in st.session_state:
        st.session_state.base_url_input = config.get("base_url", config.get("url", ""))
    if "model_input" not in st.session_state:
        st.session_state.model_input = config.get("model", "")

    st.markdown("### 🎯 智能诊断流程")
    st.info("请先在左侧配置模型参数并上传数据文件，然后点击开始诊断按钮")

    with st.sidebar:
        st.header("💾 API 配置")

        api_key_value = st.text_input(
            "API Key",
            value=st.session_state.api_key_input,
            type="password",
            placeholder="请输入您的 API Key",
            help="用于访问AI模型的密钥",
            key="api_key_widget"
        )
        st.session_state.api_key_input = api_key_value

        base_url_value = st.text_input(
            "Base URL",
            value=st.session_state.base_url_input,
            placeholder="请输入API地址，例如 https://api.openai.com/v1",
            help="AI模型的访问地址",
            key="base_url_widget"
        )
        st.session_state.base_url_input = base_url_value

        model_value = st.text_input(
            "Model",
            value=st.session_state.model_input,
            placeholder="请输入模型型号，例如 gpt-4o",
            help="使用的具体AI模型版本",
            key="model_widget"
        )
        st.session_state.model_input = model_value

        st.divider()

        col1, col2 = st.columns(2)
        with col1:
            if st.button("💾 保存 API 配置", use_container_width=True):
                save_config(
                    st.session_state.api_key_input,
                    st.session_state.base_url_input,
                    st.session_state.model_input
                )
                st.success("✅ API 配置已保存")

        with col2:
            if st.button("🗑️ 清除 API Key", use_container_width=True):
                clear_api_key()
                st.session_state.api_key_input = ""
                st.rerun()

        st.divider()

        if st.button("🧹 清理所有缓存文件", use_container_width=True):
            deleted = clear_cache()
            if deleted:
                st.success(f"✅ 已清理 {len(deleted)} 个缓存文件")
            else:
                st.info("📁 缓存文件夹为空，无需清理")

    user_rule = st.text_area(
        "👨‍🏫 教师特别叮嘱 (选填)",
        placeholder="例如：该班级近期正处于伤病恢复期，绝对禁止高强度跳跃动作；或者：下周要进行引体向上测验，请在作业中着重强化上肢力量...",
        help="如果不填，AI将完全根据体测数据自动生成计划。"
    )

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        start_button = st.button("🚀 开始智能诊断", type="primary", use_container_width=True)

    if start_button:
        api_key = st.session_state.api_key_input
        base_url = st.session_state.base_url_input
        model = st.session_state.model_input
        uploaded_file = st.session_state.get("uploaded_file", None)

        if not api_key:
            st.error("⚠️ 请填写 API Key")
            st.stop()
        elif not base_url:
            st.error("⚠️ 请填写 Base URL")
            st.stop()
        elif not model:
            st.error("⚠️ 请填写 Model")
            st.stop()

        if not uploaded_file:
            st.error("🚨 请先上传 Excel 数据文件！")
            st.stop()

        temp_data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "temp_data")
        os.makedirs(temp_data_dir, exist_ok=True)

        temp_file_path = os.path.join(temp_data_dir, "raw_data.xlsx")
        with open(temp_file_path, "wb") as f:
            f.write(uploaded_file.getvalue())

        config_data = {
            "api_key": api_key,
            "base_url": base_url,
            "model": model,
            "user_rule": user_rule
        }
        config_file_path = os.path.join(temp_data_dir, "config.json")
        with open(config_file_path, "w", encoding="utf-8") as f:
            json.dump(config_data, f, ensure_ascii=False, indent=2)

        try:
            with st.spinner("🤖 正在进行智能诊断，请稍候..."):
                report_path = run_pipeline()

                if report_path and os.path.exists(report_path):
                    st.session_state.report_path = report_path
                    st.session_state.app_state = "dashboard"
                    st.rerun()
                else:
                    st.error(f"❌ 报告生成失败：文件路径不存在 - {report_path}")
                    st.warning("请检查数据文件格式是否正确，或查看控制台获取详细错误信息")
        except Exception as e:
            st.error(f"❌ 诊断过程中出现错误: {str(e)}")
            st.warning("请检查数据文件格式是否正确，或查看控制台获取详细错误信息")
