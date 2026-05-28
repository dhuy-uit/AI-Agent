import asyncio
try:
    asyncio.get_event_loop()
except RuntimeError:
    asyncio.set_event_loop(asyncio.new_event_loop())

import os
import time
import streamlit as st
from agno.agent import Agent
from agno.models.google import Gemini
from agno.models.ollama import Ollama
from agno.tools.arxiv import ArxivTools
from dotenv import load_dotenv

load_dotenv()

# ─────────────────────────────────────────────
#  PAGE CONFIG
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="AI ArXiv Researcher",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
#  GLOBAL CSS
# ─────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

/* ── Root variables ── */
:root {
    --bg:        #0a0e17;
    --surface:   #111827;
    --surface2:  #1a2235;
    --border:    #1e2d45;
    --accent:    #3b82f6;
    --accent2:   #6366f1;
    --accent3:   #f59e0b;
    --text:      #e2e8f0;
    --muted:     #64748b;
    --user-bg:   #1e3a5f;
    --bot-bg:    #162032;
    --success:   #10b981;
    --error:     #ef4444;
    --warning:   #f59e0b;
}

/* ── Base ── */
html, body, [data-testid="stAppViewContainer"] {
    background: var(--bg) !important;
    font-family: 'Sora', sans-serif;
    color: var(--text);
}

[data-testid="stHeader"] { background: transparent !important; }

/* ── Hide Streamlit branding ── */
#MainMenu, footer, [data-testid="stToolbar"] { display: none !important; }

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 5px; }
::-webkit-scrollbar-track { background: var(--bg); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 10px; }
::-webkit-scrollbar-thumb:hover { background: var(--accent); }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: var(--surface) !important;
    border-right: 1px solid var(--border) !important;
}
[data-testid="stSidebar"] * { color: var(--text) !important; }

/* ── Sidebar inputs ── */
[data-testid="stSidebar"] .stTextInput input,
[data-testid="stSidebar"] .stSelectbox select,
[data-testid="stSidebar"] [data-baseweb="select"] {
    background: var(--surface2) !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
    color: var(--text) !important;
    font-family: 'Sora', sans-serif !important;
}
[data-testid="stSidebar"] [data-baseweb="select"] > div {
    background: var(--surface2) !important;
    border-color: var(--border) !important;
}

/* ── Main content area ── */
[data-testid="stMainBlockContainer"] {
    padding: 0 2rem 2rem 2rem !important;
}

/* ── Header ── */
.hero-header {
    text-align: center;
    padding: 2.5rem 1rem 1rem;
    margin-bottom: 1rem;
}
.hero-title {
    font-size: 2.4rem;
    font-weight: 700;
    background: linear-gradient(135deg, #3b82f6 0%, #6366f1 50%, #a78bfa 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    letter-spacing: -0.5px;
    line-height: 1.2;
    margin: 0 0 0.5rem 0;
}
.hero-subtitle {
    font-size: 0.85rem;
    color: var(--muted);
    font-weight: 400;
    letter-spacing: 0.05em;
}
.hero-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    background: linear-gradient(135deg, rgba(59,130,246,0.15), rgba(99,102,241,0.15));
    border: 1px solid rgba(99,102,241,0.3);
    border-radius: 999px;
    padding: 0.25rem 1rem;
    font-size: 0.78rem;
    color: #a5b4fc;
    margin-top: 0.5rem;
}

/* ── Divider ── */
.gradient-divider {
    height: 1px;
    background: linear-gradient(90deg, transparent, var(--accent), var(--accent2), transparent);
    margin: 1rem 0 1.5rem;
    border: none;
    opacity: 0.4;
}

/* ── Chat area wrapper ── */
.chat-area {
    max-width: 860px;
    margin: 0 auto;
}

/* ── Chat messages ── */
.chat-wrapper {
    display: flex;
    flex-direction: column;
    gap: 1rem;
    margin-bottom: 1.5rem;
}

.msg-row {
    display: flex;
    align-items: flex-start;
    gap: 0.75rem;
    animation: fadeSlide 0.35s ease forwards;
    opacity: 0;
}
@keyframes fadeSlide {
    from { opacity: 0; transform: translateY(12px); }
    to   { opacity: 1; transform: translateY(0); }
}

.msg-row.user  { flex-direction: row-reverse; }

.avatar {
    width: 38px;
    height: 38px;
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.1rem;
    flex-shrink: 0;
}
.avatar.user { background: linear-gradient(135deg, #3b82f6, #6366f1); }
.avatar.bot  { background: linear-gradient(135deg, #f59e0b, #ef4444); }

.bubble {
    max-width: 78%;
    padding: 0.9rem 1.2rem;
    border-radius: 16px;
    line-height: 1.65;
    font-size: 0.92rem;
    word-break: break-word;
}
.bubble.user {
    background: var(--user-bg);
    border: 1px solid rgba(59,130,246,0.25);
    border-top-right-radius: 4px;
}
.bubble.bot {
    background: var(--bot-bg);
    border: 1px solid var(--border);
    border-top-left-radius: 4px;
}
.bubble.error-bubble {
    background: rgba(239,68,68,0.08);
    border: 1px solid rgba(239,68,68,0.3);
}
.bubble.error-bubble .error-title {
    color: var(--error);
    font-weight: 600;
    margin-bottom: 0.4rem;
    font-size: 0.9rem;
}
.bubble.error-bubble .error-body {
    color: #fca5a5;
    font-size: 0.84rem;
}
.bubble code {
    background: rgba(255,255,255,0.06);
    border-radius: 6px;
    padding: 0.15em 0.4em;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.85em;
    color: #93c5fd;
}
.bubble pre {
    background: rgba(0,0,0,0.35);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 0.9rem;
    overflow-x: auto;
    margin: 0.6rem 0 0;
}
.bubble a { color: #60a5fa; }

/* ── Thinking indicator ── */
.thinking-indicator {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    color: var(--muted);
    font-size: 0.82rem;
    padding: 0.5rem 0;
}
.thinking-dots { display: flex; gap: 4px; }
.thinking-dots span {
    width: 7px; height: 7px;
    background: var(--accent);
    border-radius: 50%;
    animation: bounce 1.2s infinite;
}
.thinking-dots span:nth-child(2) { animation-delay: 0.2s; }
.thinking-dots span:nth-child(3) { animation-delay: 0.4s; }
@keyframes bounce {
    0%, 80%, 100% { transform: scale(0.7); opacity: 0.5; }
    40%           { transform: scale(1);   opacity: 1; }
}

/* ── Tool badge ── */
.tool-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    background: rgba(245,158,11,0.12);
    border: 1px solid rgba(245,158,11,0.25);
    border-radius: 999px;
    padding: 0.2rem 0.7rem;
    font-size: 0.75rem;
    color: #fbbf24;
    margin-bottom: 0.6rem;
}

/* ── Chat input override ── */
[data-testid="stChatInputContainer"] {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 16px !important;
    padding: 0.25rem 0.5rem !important;
    max-width: 860px;
    margin: 0 auto;
}
[data-testid="stChatInputContainer"]:focus-within {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 3px rgba(59,130,246,0.1) !important;
}
[data-testid="stChatInput"] {
    background: transparent !important;
    color: var(--text) !important;
    font-family: 'Sora', sans-serif !important;
    font-size: 0.92rem !important;
}
[data-testid="stChatInputSubmitButton"] button {
    background: linear-gradient(135deg, var(--accent), var(--accent2)) !important;
    border-radius: 10px !important;
    border: none !important;
}

/* ── Stats bar ── */
.stats-bar {
    display: flex;
    gap: 1rem;
    justify-content: center;
    margin: 0.75rem 0;
    flex-wrap: wrap;
}
.stat-chip {
    display: flex;
    align-items: center;
    gap: 0.4rem;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 999px;
    padding: 0.25rem 0.85rem;
    font-size: 0.78rem;
    color: var(--muted);
}
.stat-chip strong { color: var(--text); font-weight: 500; }

/* ── Sidebar section label ── */
.sidebar-label {
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: var(--muted) !important;
    margin: 1rem 0 0.3rem;
    font-weight: 600;
}

/* ── Buttons ── */
.stButton button {
    background: var(--surface2) !important;
    border: 1px solid var(--border) !important;
    color: var(--text) !important;
    border-radius: 10px !important;
    font-family: 'Sora', sans-serif !important;
    font-size: 0.85rem !important;
    transition: all 0.2s !important;
}
.stButton button:hover {
    border-color: var(--accent) !important;
    color: #93c5fd !important;
}

/* ── Welcome card ── */
.welcome-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 20px;
    padding: 2rem;
    text-align: center;
    max-width: 560px;
    margin: 2rem auto;
}
.welcome-card h3 {
    font-size: 1.1rem;
    font-weight: 600;
    color: var(--text);
    margin: 0.75rem 0 0.5rem;
}
.welcome-card p {
    font-size: 0.85rem;
    color: var(--muted);
    line-height: 1.6;
    margin-bottom: 1.2rem;
}
.example-chips {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    justify-content: center;
    margin-top: 0.5rem;
}
.example-chip {
    background: rgba(59,130,246,0.1);
    border: 1px solid rgba(59,130,246,0.2);
    border-radius: 999px;
    padding: 0.3rem 0.85rem;
    font-size: 0.8rem;
    color: #93c5fd;
    cursor: pointer;
    transition: all 0.2s;
}
.example-chip:hover {
    background: rgba(59,130,246,0.2);
}

/* ── Alert box ── */
.alert-box {
    background: rgba(245,158,11,0.08);
    border: 1px solid rgba(245,158,11,0.25);
    border-radius: 12px;
    padding: 0.75rem 1rem;
    font-size: 0.82rem;
    color: #fde68a;
    margin-bottom: 1rem;
}
.alert-box strong { color: #fbbf24; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
#  SIDEBAR
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="text-align:center; padding: 1.2rem 0 0.5rem;">
        <span style="font-size:2.5rem;">🎓</span>
        <div style="font-size:1rem; font-weight:700; color:#e2e8f0; margin-top:0.4rem;">ArXiv Researcher</div>
        <div style="font-size:0.75rem; color:#64748b; margin-top:0.2rem;">AI-powered paper search</div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    st.markdown('<p class="sidebar-label">🔑 API Configuration</p>', unsafe_allow_html=True)

    api_key_input = st.text_input(
        "Google Gemini API Key",
        type="password",
        placeholder="AIza...",
        value=os.getenv("GOOGLE_API_KEY", ""),
        help="Lấy key miễn phí tại: https://aistudio.google.com/apikey",
    )
    if api_key_input:
        os.environ["GOOGLE_API_KEY"] = api_key_input

    st.markdown('<p class="sidebar-label">⚙️ Provider</p>', unsafe_allow_html=True)

    provider = st.radio(
        "Chọn AI Provider",
        options=["☁️ Gemini (Google)", "🦙 Ollama (Local)"],
        index=0,
        help="Ollama chạy local, không cần API key, không tốn token",
    )

    st.markdown('<p class="sidebar-label">🤖 Model</p>', unsafe_allow_html=True)

    if provider == "☁️ Gemini (Google)":
        model_choice = st.selectbox(
            "Gemini Model",
            options=[
                "gemini-2.5-flash-lite",
                "gemini-2.5-flash",
                "gemini-2.5-pro",
            ],
            index=0,
            help="gemini-2.5-flash-lite: nhẹ nhất, quota cao nhất",
        )
        ollama_host = None
    else:
        model_choice = st.selectbox(
            "Ollama Model",
            options=[
                "qwen2.5:7b",
                "qwen2.5:14b",
                "llama3.1:8b",
                "llama3.2:3b",
                "mistral:7b",
                "deepseek-r1:7b",
            ],
            index=0,
            help="Phải ollama pull <model> trước. qwen2.5 tốt nhất cho tool use.",
        )
        ollama_host = st.text_input(
            "Ollama Host",
            value="http://localhost:11434",
            help="Mặc định: http://localhost:11434",
        )
        st.markdown("""
        <div style="background:rgba(245,158,11,0.08);border:1px solid rgba(245,158,11,0.2);
             border-radius:10px;padding:0.6rem 0.8rem;font-size:0.75rem;color:#fde68a;margin-top:0.5rem;">
            <strong>⚡ Setup Ollama:</strong><br>
            1. Cài: <code>https://ollama.com</code><br>
            2. Pull model: <code>ollama pull qwen2.5:7b</code><br>
            3. Đảm bảo Ollama đang chạy
        </div>
        """, unsafe_allow_html=True)

    max_results = st.slider("Số bài báo tối đa", min_value=1, max_value=10, value=5)

    lang_choice = st.selectbox(
        "Ngôn ngữ phản hồi",
        ["Tiếng Việt", "English", "Song ngữ (Việt + EN)"],
        index=0,
    )

    st.divider()

    st.markdown('<p class="sidebar-label">💬 Session</p>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        if st.button("🗑️ Xoá chat", use_container_width=True):
            st.session_state.messages = []
            st.session_state.agent = None
            st.rerun()
    with col2:
        msg_count = len([m for m in st.session_state.get("messages", []) if m["role"] == "user"])
        st.metric("Câu hỏi", msg_count)

    st.divider()

    st.markdown("""
    <div style="font-size:0.75rem; color:#475569; line-height:1.6; padding-bottom:1rem;">
        <strong style="color:#64748b;">💡 Gợi ý tìm kiếm:</strong><br>
        • "deep learning image segmentation"<br>
        • "large language models 2024"<br>
        • "reinforcement learning robotics"<br>
        • "transformer architecture survey"
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div style="font-size:0.73rem; color:#334155; text-align:center; border-top: 1px solid #1e2d45; padding-top: 0.75rem;">
        Phát triển bởi <strong style="color:#60a5fa;">Cao Phan Đức Huy</strong><br>
        <span style="color:#475569;">24520653 · UIT</span>
    </div>
    """, unsafe_allow_html=True)


# ─────────────────────────────────────────────
#  BUILD AGENT
# ─────────────────────────────────────────────
lang_instructions = {
    "Tiếng Việt": "Luôn trả lời bằng Tiếng Việt. Tóm tắt bài báo gồm: Tên, Tác giả, Năm, và Nội dung chính.",
    "English": "Always respond in English. Summarize papers with: Title, Authors, Year, and Key Contributions.",
    "Song ngữ (Việt + EN)": "Trả lời song ngữ: tiêu đề bằng English, nội dung chính bằng Tiếng Việt.",
}

def get_agent(model_id: str):
    """Create or recreate agent when settings change."""
    cache_key = f"agent_{provider}_{model_id}_{lang_choice}"
    if st.session_state.get("agent_key") != cache_key or st.session_state.get("agent") is None:
        try:
            if provider == "🦙 Ollama (Local)":
                host = ollama_host or "http://localhost:11434"
                model_obj = Ollama(id=model_id, host=host)
            else:
                model_obj = Gemini(id=model_id)

            agent = Agent(
                name="ArXiv Research Assistant",
                model=model_obj,
                tools=[ArxivTools()],
                num_history_messages=20,
                markdown=True,
                instructions=[
                    "Bạn là trợ lý nghiên cứu khoa học AI chuyên về ArXiv.",
                    f"Mỗi lần tìm kiếm, hãy lấy tối đa {max_results} bài báo liên quan nhất.",
                    lang_instructions[lang_choice],
                    "Trình bày rõ ràng với emoji, số thứ tự, và định dạng Markdown đẹp.",
                    "Nếu người dùng hỏi về kiến thức cũ trong phiên chat, hãy nhớ lại và trả lời dựa trên lịch sử.",
                    "Luôn bao gồm link ArXiv (arxiv.org/abs/XXXX) nếu có.",
                ],
            )
            st.session_state.agent = agent
            st.session_state.agent_key = cache_key
        except Exception as e:
            return None, str(e)
    return st.session_state.get("agent"), None


# ─────────────────────────────────────────────
#  ERROR PARSER
# ─────────────────────────────────────────────
def parse_error(raw: str) -> tuple[str, str]:
    """Return (title, friendly_message) for known errors."""
    msg = raw.lower()
    if "429" in raw or "resource_exhausted" in msg or "quota" in msg:
        return (
            "⚠️ Quota API vượt giới hạn",
            "**Bạn đã hết quota free tier của Gemini.**\n\n"
            "**Cách khắc phục:**\n"
            "- Đổi model sang **gemini-2.0-flash-lite** (sidebar bên trái)\n"
            "- Đợi ~1 phút rồi thử lại\n"
            "- Lấy API key mới tại [Google AI Studio](https://aistudio.google.com/apikey)\n"
            "- Nâng cấp lên Gemini paid plan",
        )
    if "api_key" in msg or "api key" in msg or "authentication" in msg or ("invalid" in msg and "key" in msg):
        return (
            "🔑 Lỗi xác thực API",
            "API key không hợp lệ hoặc chưa được nhập.\n\n"
            "Vui lòng nhập **Google Gemini API Key** hợp lệ ở sidebar bên trái.\n"
            "Lấy key miễn phí tại: [aistudio.google.com/apikey](https://aistudio.google.com/apikey)",
        )
    if ("not found" in msg or "404" in raw or "not_found" in msg) and "model" in msg:
        return (
            "🚫 Model không được hỗ trợ",
            "Model này không tồn tại hoặc không khả dụng ở API version hiện tại.\n\n"
            "**Hãy chọn model khác trong sidebar**, ví dụ:\n"
            "- `gemini-2.0-flash-lite` ← **khuyên dùng** (free tier, ổn định)\n"
            "- `gemini-2.0-flash`\n"
            "- `gemini-2.5-flash-preview-05-20`",
        )
    if "not found" in msg or "404" in raw:
        return (
            "🔍 Không tìm thấy kết quả",
            "Không tìm thấy bài báo nào phù hợp. Hãy thử từ khoá tiếng Anh hoặc rộng hơn.",
        )
    return ("❌ Lỗi không xác định", f"Chi tiết lỗi:\n```\n{raw[:600]}\n```")


# ─────────────────────────────────────────────
#  SESSION STATE INIT
# ─────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "agent" not in st.session_state:
    st.session_state.agent = None
if "agent_key" not in st.session_state:
    st.session_state.agent_key = None


# ─────────────────────────────────────────────
#  HEADER
# ─────────────────────────────────────────────
st.markdown("""
<div class="hero-header">
    <div class="hero-title">🎓 AI ArXiv Scientific Researcher</div>
    <div class="hero-subtitle">Tìm kiếm & tóm tắt bài báo khoa học bằng trí tuệ nhân tạo</div>
    <div class="hero-badge">
        <span>⚡</span> Powered by Gemini &amp; AgnoAI · ArXiv Database
    </div>
</div>
<div class="gradient-divider"></div>
""", unsafe_allow_html=True)

# Stats bar
total_msgs = len(st.session_state.messages)
user_msgs  = len([m for m in st.session_state.messages if m["role"] == "user"])
provider_icon = "☁️" if provider == "☁️ Gemini (Google)" else "🦙"
st.markdown(f"""
<div class="stats-bar">
    <div class="stat-chip">{provider_icon} Model: <strong>{model_choice}</strong></div>
    <div class="stat-chip">🌐 Lang: <strong>{lang_choice}</strong></div>
    <div class="stat-chip">💬 Tin nhắn: <strong>{total_msgs}</strong></div>
    <div class="stat-chip">📄 Kết quả/lần: <strong>{max_results}</strong></div>
</div>
""", unsafe_allow_html=True)

# API key warning
if provider == "☁️ Gemini (Google)" and not os.getenv("GOOGLE_API_KEY"):
    st.markdown("""
    <div class="alert-box">
        <strong>⚠️ Chưa có API Key!</strong>
        Vui lòng nhập Google Gemini API Key ở <strong>sidebar bên trái</strong>.
        Lấy key miễn phí tại: <a href="https://aistudio.google.com/apikey" style="color:#fbbf24;">aistudio.google.com</a>
    </div>
    """, unsafe_allow_html=True)
elif provider == "🦙 Ollama (Local)":
    st.markdown(f"""
    <div style="background:rgba(16,185,129,0.08);border:1px solid rgba(16,185,129,0.2);
         border-radius:12px;padding:0.6rem 1rem;font-size:0.82rem;color:#6ee7b7;margin-bottom:1rem;">
        🦙 <strong>Ollama Local</strong> — Không cần API key · Chạy offline · Model: <code>{model_choice}</code>
    </div>
    """, unsafe_allow_html=True)


# ─────────────────────────────────────────────
#  CHAT HISTORY RENDER
# ─────────────────────────────────────────────
def render_message(role: str, content: str, is_error: bool = False):
    avatar = "👤" if role == "user" else "🤖"
    row_cls = "user" if role == "user" else "bot"
    bubble_cls = f"bubble {row_cls}" + (" error-bubble" if is_error else "")

    if is_error:
        lines = content.split("\n", 1)
        title = lines[0].replace("**", "").strip()
        body  = lines[1] if len(lines) > 1 else ""
        inner = f'<div class="error-title">{title}</div><div class="error-body">{body}</div>'
    else:
        inner = content

    st.markdown(f"""
    <div class="msg-row {row_cls}">
        <div class="avatar {row_cls}">{avatar}</div>
        <div class="{bubble_cls}">{inner}</div>
    </div>
    """, unsafe_allow_html=True)


# Render history
if st.session_state.messages:
    st.markdown('<div class="chat-area"><div class="chat-wrapper">', unsafe_allow_html=True)
    for msg in st.session_state.messages:
        render_message(msg["role"], msg["content"], is_error=msg.get("is_error", False))
    st.markdown('</div></div>', unsafe_allow_html=True)
else:
    # Welcome card
    st.markdown("""
    <div class="welcome-card">
        <div style="font-size:3rem;">🔬</div>
        <h3>Bắt đầu tìm kiếm nghiên cứu</h3>
        <p>Nhập chủ đề bạn quan tâm, AI sẽ tìm kiếm và tóm tắt
        các bài báo mới nhất từ kho lưu trữ ArXiv.</p>
        <div class="example-chips">
            <span class="example-chip">🧠 Deep Learning</span>
            <span class="example-chip">🤖 LLM Agents</span>
            <span class="example-chip">👁️ Computer Vision</span>
            <span class="example-chip">🧬 Bioinformatics</span>
            <span class="example-chip">📡 Wireless Comm</span>
            <span class="example-chip">🔐 Cybersecurity</span>
        </div>
    </div>
    """, unsafe_allow_html=True)


# ─────────────────────────────────────────────
#  CHAT INPUT
# ─────────────────────────────────────────────
if prompt := st.chat_input("🔍  Nhập chủ đề bạn muốn nghiên cứu..."):

    # Append user message
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Re-render all messages (including new user msg)
    st.markdown('<div class="chat-area"><div class="chat-wrapper">', unsafe_allow_html=True)
    for msg in st.session_state.messages:
        render_message(msg["role"], msg["content"], is_error=msg.get("is_error", False))

    # Thinking indicator
    st.markdown("""
    <div class="msg-row bot">
        <div class="avatar bot">🤖</div>
        <div class="bubble bot" style="padding:0.7rem 1.1rem;">
            <div class="tool-badge">🔎 Đang tìm kiếm trên ArXiv...</div>
            <div class="thinking-indicator">
                <div class="thinking-dots">
                    <span></span><span></span><span></span>
                </div>
                Đang phân tích và tóm tắt bài báo
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown('</div></div>', unsafe_allow_html=True)

    # ── Run agent ──
    agent, init_error = get_agent(model_choice)

    if init_error:
        title, body = parse_error(init_error)
        reply = f"**{title}**\n{body}"
        is_error = True
    elif provider == "☁️ Gemini (Google)" and not os.getenv("GOOGLE_API_KEY"):
        title = "🔑 Chưa có API Key"
        body  = "Vui lòng nhập **Google Gemini API Key** ở sidebar bên trái."
        reply = f"**{title}**\n{body}"
        is_error = True
    else:
        MAX_RETRIES = 2
        for attempt in range(MAX_RETRIES + 1):
            try:
                if attempt > 0:
                    time.sleep(3 * attempt)   # back-off: 3s, 6s
                response = agent.run(prompt)
                raw_content = response.content if response and response.content else ""

                lc = raw_content.lower()
                # Detect API-level errors returned as string content
                if ('"code"' in raw_content or '"error"' in raw_content or
                        "resource_exhausted" in lc or "not_found" in lc or
                        "quota" in lc or "api_key" in lc or
                        ("error" in lc and ("429" in raw_content or "404" in raw_content or "401" in raw_content))):
                    title, body = parse_error(raw_content)
                    reply    = f"**{title}**\n{body}"
                    is_error = True
                    break
                # Detect ArXiv rate limit in model's natural language reply
                elif ("quá nhiều yêu cầu" in lc or "rate limit" in lc or
                      "too many requests" in lc or "không thể truy xuất" in lc):
                    if attempt < MAX_RETRIES:
                        time.sleep(4)          # wait before retry
                        continue
                    reply = (
                        "**⏳ ArXiv đang bị rate limit**\n\n"
                        "ArXiv giới hạn số lượng request/giây. "
                        "Hãy **đợi ~10 giây** rồi thử lại.\n\n"
                        "Hoặc thử từ khoá tiếng Anh ngắn hơn (vd: `deep learning` thay vì `matlab`)."
                    )
                    is_error = True
                    break
                elif raw_content:
                    reply    = raw_content
                    is_error = False
                    break
                else:
                    reply    = "Không nhận được phản hồi từ AI. Hãy thử lại."
                    is_error = False
                    break
            except Exception as e:
                if attempt < MAX_RETRIES:
                    time.sleep(3 * (attempt + 1))
                    continue
                title, body = parse_error(str(e))
                reply    = f"**{title}**\n{body}"
                is_error = True
                break

    # Save and rerun to display cleanly
    st.session_state.messages.append({
        "role": "assistant",
        "content": reply,
        "is_error": is_error,
    })
    st.rerun()