import streamlit as st
import os
from dotenv import load_dotenv

# Import các components từ dự án
from src.core.openai_provider import OpenAIProvider
from src.agent.agent import ReActAgent
from src.agent.chatbot import BaselineChatbot
from src.tools.travel_tools import TRAVEL_TOOLS, TOOL_FUNCTIONS
from src.telemetry.logger import logger

# ==========================================
# CẤU HÌNH GIAO DIỆN STREAMLIT
# ==========================================
st.set_page_config(
    page_title="Travel AI: Chatbot vs Agent",
    page_icon="✈️",
    layout="wide"
)

st.title("✈️ So sánh AI: Chatbot thuần vs ReAct Agent")
st.markdown("Kiểm thử sự khác biệt giữa một Chatbot thông thường (chỉ dùng dữ liệu được train) và một Agent (có khả năng tự lên mạng tìm Data).")

# ==========================================
# KHỞI TẠO STATE & MODELS
# ==========================================
if "messages" not in st.session_state:
    st.session_state.messages = []

if "all_metrics" not in st.session_state:
    st.session_state.all_metrics = []

if "llm_provider" not in st.session_state:
    load_dotenv()
    try:
        # Chuyển qua sử dụng OpenAI GPT-4o để không bị giới hạn token nhỏ lẻ
        st.session_state.llm_provider = OpenAIProvider(model_name="gpt-4o")
        
        # Khởi tạo Chatbot
        st.session_state.chatbot = BaselineChatbot(llm=st.session_state.llm_provider)
        
        # Khởi tạo ReAct Agent Bản Cũ (Không có Guardrails)
        st.session_state.agent_unsafe = ReActAgent(
            llm=st.session_state.llm_provider,
            tools=TRAVEL_TOOLS,
            tool_functions=TOOL_FUNCTIONS,
            max_steps=10,
            use_guardrails=False
        )
        
        # Khởi tạo ReAct Agent Bản Tiêu Chuẩn (Chuẩn 5 bước)
        st.session_state.agent_safe = ReActAgent(
            llm=st.session_state.llm_provider,
            tools=TRAVEL_TOOLS,
            tool_functions=TOOL_FUNCTIONS,
            max_steps=10,
            use_guardrails=True
        )
    except Exception as e:
        st.error(f"Lỗi khởi tạo LLM: {str(e)}")

# ==========================================
# SIDEBAR LỰA CHỌN CHẾ ĐỘ
# ==========================================
st.sidebar.markdown("### ⚙️ Cài đặt")
mode = st.sidebar.radio(
    "Chọn chế độ hoạt động:",
    (
        "Chatbot Cơ bản (1-shot)", 
        "ReAct Agent Không Kiểm Soát (Dễ ảo giác)", 
        "ReAct Agent Toàn Diện (Khung 5 bước & Hàng rào)"
    ),
    help="Dùng để so sánh tác dụng của Prompt Engineering."
)

st.sidebar.markdown("---")
st.sidebar.markdown("### 🔑 Trạng thái API")
st.sidebar.success("✅ OPENAI" if os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_API_KEY") != "your_openai_api_key_here" else "❌ Thiếu OPENAI_API_KEY")
st.sidebar.success("✅ SERPAPI" if os.getenv("SERPAPI_API_KEY") else "❌ Thiếu SERPAPI")
st.sidebar.success("✅ OPENWEATHER" if os.getenv("OPENWEATHER_API_KEY") else "❌ Thiếu OPENWEATHER")

st.sidebar.markdown("---")
if st.sidebar.button("🗑️ Xoá lịch sử chat"):
    st.session_state.messages = []
    st.rerun()

# ==========================================
# DASHBOARD METRICS CHI TIẾT
# ==========================================
st.markdown("---")
st.markdown("### 📊 Metrics Trực Gọi Dữ Liệu (Performance)")

# Tính toán các chỉ số
latencies = [m["latency_ms"] for m in st.session_state.all_metrics]
total_tokens_all = sum([m["total_tokens"] for m in st.session_state.all_metrics])
total_cost_all = sum([m["cost"] for m in st.session_state.all_metrics])
num_tasks = len(st.session_state.all_metrics)

avg_latency = sorted(latencies)[len(latencies)//2] if latencies else 0 # P50 Approximation
max_latency = max(latencies) if latencies else 0 # P100 as proxy for max/P99 in small sample
avg_tokens = total_tokens_all // num_tasks if num_tasks > 0 else 0

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric(label="Average Latency (P50)", value=f"{avg_latency} ms")
with col2:
    st.metric(label="Max Latency", value=f"{max_latency} ms")
with col3:
    st.metric(label="Average Tokens / Task", value=f"{avg_tokens}")
with col4:
    st.metric(label="Total Cost of Test Suite", value=f"${total_cost_all:.5f}")
    
st.markdown("---")

# ==========================================
# HIỂN THỊ LỊCH SỬ CHAT
# ==========================================
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# ==========================================
# XỬ LÝ USER INPUT
# ==========================================
# Trải nghiệm giao diện
if user_input := st.chat_input("Ví dụ: Thời tiết Đà Lạt ngày mai sao? Tìm khách sạn dưới 500k."):
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("🤖 Đang xử lý yêu cầu..."):
            try:
                if mode == "Chatbot Cơ bản (1-shot)":
                    final_answer = st.session_state.chatbot.run(user_input)
                    st.session_state.all_metrics.append(st.session_state.chatbot.latest_metrics)
                    st.markdown("**[CHẾ ĐỘ CHATBOT]**\n\n" + final_answer)
                    st.session_state.messages.append({"role": "assistant", "content": "**[CHẾ ĐỘ CHATBOT]**\n\n" + final_answer})
                    
                elif mode == "ReAct Agent Không Kiểm Soát (Dễ ảo giác)":
                    final_answer = st.session_state.agent_unsafe.run(user_input)
                    st.session_state.all_metrics.append(st.session_state.agent_unsafe.latest_metrics)
                    st.markdown("**[CHẾ ĐỘ AGENT CŨ (LỖI)]**\n\n" + final_answer)
                    st.session_state.messages.append({"role": "assistant", "content": "**[CHẾ ĐỘ AGENT CŨ (LỖI)]**\n\n" + final_answer})
                    
                else: # ReAct Agent Toàn Diện
                    final_answer = st.session_state.agent_safe.run(user_input)
                    st.session_state.all_metrics.append(st.session_state.agent_safe.latest_metrics)
                    st.markdown("**[CHẾ ĐỘ AGENT HOÀN THIỆN]**\n\n" + final_answer)
                    st.session_state.messages.append({"role": "assistant", "content": "**[CHẾ ĐỘ AGENT HOÀN THIỆN]**\n\n" + final_answer})
                
                st.rerun() # Refresh dashboard
                    
            except Exception as e:
                error_msg = f"Đã xảy ra lỗi: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})
