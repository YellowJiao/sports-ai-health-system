import streamlit as st
from ui_components.upload_view import render_upload_page
from ui_components.dashboard_view import render_dashboard

st.set_page_config(
    page_title="体育智能诊断",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🏃‍♂️ 体育智能诊断系统")

if "app_state" not in st.session_state:
    st.session_state.app_state = "upload"

with st.sidebar:
    st.header("📊 数据上传")
    st.session_state.uploaded_file = st.file_uploader(
        "上传Excel文件",
        type=['xlsx'],
        help="请上传包含体育数据的Excel文件"
    )

if st.session_state.app_state == "upload":
    render_upload_page()
elif st.session_state.app_state == "dashboard":
    render_dashboard()