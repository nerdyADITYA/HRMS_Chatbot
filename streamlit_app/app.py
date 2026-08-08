import json
import time
import requests
import streamlit as st

st.set_page_config(
    page_title="HRMS & Policy AI Assistant",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_BASE = "http://localhost:8000/api/v1"

# Modern CSS Styling & Design System
st.markdown("""
<style>
    /* Global Container Adjustments */
    .stApp {
        background-color: #0B0F19;
        color: #F3F4F6;
    }
    
    /* Header Typography */
    .main-header {
        font-size: 2.2rem;
        font-weight: 800;
        background: linear-gradient(135deg, #818CF8 0%, #38BDF8 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
        letter-spacing: -0.02em;
    }
    
    .sub-header {
        font-size: 1.05rem;
        color: #9CA3AF;
        margin-bottom: 1.5rem;
        font-weight: 400;
    }
    
    /* Source Cards */
    .source-card {
        background: #111827;
        border: 1px solid #1F2937;
        border-left: 4px solid #38BDF8;
        padding: 0.9rem;
        margin: 0.6rem 0;
        border-radius: 8px;
        color: #F3F4F6;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.2);
    }
    
    .source-title {
        color: #38BDF8;
        font-weight: 700;
        font-size: 0.95rem;
    }
    
    .source-badge {
        background: #1F2937;
        color: #9CA3AF;
        font-size: 0.75rem;
        padding: 2px 8px;
        border-radius: 4px;
        margin-left: 6px;
    }
    
    .source-score {
        background: rgba(56, 189, 248, 0.1);
        color: #38BDF8;
        font-size: 0.78rem;
        padding: 2px 8px;
        border-radius: 12px;
        font-weight: 600;
        display: inline-block;
        margin-top: 4px;
    }
    
    /* Custom Prompt Chips */
    .prompt-chip-btn {
        background-color: #1F2937;
        color: #E5E7EB;
        border: 1px solid #374151;
        border-radius: 20px;
        padding: 0.5rem 1rem;
        font-size: 0.88rem;
        cursor: pointer;
        transition: all 0.2s ease;
        text-align: left;
    }
    
    .prompt-chip-btn:hover {
        background-color: #374151;
        border-color: #60A5FA;
        color: #FFFFFF;
    }
    
    /* Stat Metric Cards */
    .stat-card {
        background: linear-gradient(145deg, #111827, #1F2937);
        border: 1px solid #374151;
        border-radius: 12px;
        padding: 1.25rem;
        text-align: center;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.3);
    }
    
    .stat-val {
        font-size: 2.2rem;
        font-weight: 800;
        color: #60A5FA;
        line-height: 1.2;
    }
    
    .stat-lbl {
        font-size: 0.85rem;
        color: #9CA3AF;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-top: 0.4rem;
        font-weight: 600;
    }
    
    /* Custom Sidebar Styling */
    section[data-testid="stSidebar"] {
        background-color: #0F172A;
        border-right: 1px solid #1E293B;
    }
    
    /* Button Tweaks */
    .stButton > button {
        border-radius: 8px;
        font-weight: 600;
        transition: all 0.2s ease;
    }
</style>
""", unsafe_allow_html=True)


def check_backend_health():
    try:
        r = requests.get("http://localhost:8000/health", timeout=2)
        return r.status_code == 200, r.json() if r.status_code == 200 else {}
    except Exception:
        return False, {}


def login_admin():
    try:
        r = requests.post(f"{API_BASE}/auth/login", json={"email": "admin@hrms.com", "password": "admin123"}, timeout=3)
        if r.status_code == 200:
            return r.json().get("access_token")
    except Exception:
        pass
    return None


def fetch_user_sessions(token):
    if not token:
        return []
    try:
        r = requests.get(f"{API_BASE}/chat/sessions", headers={"Authorization": f"Bearer {token}"}, timeout=3)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return []


def fetch_session_messages(token, session_id):
    if not token or not session_id:
        return []
    try:
        r = requests.get(
            f"{API_BASE}/chat/sessions/{session_id}/messages",
            headers={"Authorization": f"Bearer {token}"},
            timeout=5
        )
        if r.status_code == 200:
            msgs_data = r.json()
            formatted_msgs = []
            for m in msgs_data:
                formatted_msgs.append({
                    "role": m.get("sender"),
                    "content": m.get("content"),
                    "sources": m.get("sources") or [],
                    "generation_time": (m.get("latency_ms") / 1000.0) if m.get("latency_ms") else None
                })
            return formatted_msgs
    except Exception:
        pass
    return []


def is_insufficient_or_refusal(text: str) -> bool:
    if not text:
        return False
    lowered = text.lower()
    phrases = [
        "do not have sufficient information",
        "insufficient information",
        "no relevant information",
        "cannot answer",
        "not mentioned in the provided",
        "configured strictly as an hr",
        "check with your hr administrator"
    ]
    return any(p in lowered for p in phrases)


def format_response_with_think(text: str) -> str:
    if not text:
        return ""
    if "<think>" in text:
        parts = text.split("<think>", 1)
        before = parts[0]
        remainder = parts[1]
        if "</think>" in remainder:
            think_content, after = remainder.split("</think>", 1)
            think_lines = "\n> ".join(think_content.strip().split("\n"))
            formatted_think = f"> 🧠 **Thinking Process:**\n> {think_lines}\n\n"
            return f"{before}{formatted_think}{after.lstrip()}"
        else:
            think_lines = "\n> ".join(remainder.strip().split("\n"))
            formatted_think = f"> 🧠 **Thinking ...**\n> {think_lines}"
            return f"{before}{formatted_think}"
    return text


# Initialize Session State
if "token" not in st.session_state:
    st.session_state.token = login_admin()

if "messages" not in st.session_state:
    st.session_state.messages = []

if "current_session_id" not in st.session_state:
    st.session_state.current_session_id = None

# Auto-load session messages if active session ID exists but messages list is empty
if st.session_state.current_session_id and not st.session_state.messages:
    st.session_state.messages = fetch_session_messages(st.session_state.token, st.session_state.current_session_id)


# Sidebar Setup
is_healthy, health_info = check_backend_health()

with st.sidebar:
    st.markdown("<h2 style='margin-bottom:0;'>💼 HRMS RAG AI</h2>", unsafe_allow_html=True)
    
    if is_healthy:
        st.caption(f"🟢 **Backend Online** ({health_info.get('llm_model', 'qwen3:8b')})")
    else:
        st.caption("🔴 **Backend Offline** (Run main.py)")
        
    st.divider()

    page = st.radio("Navigation", ["💬 Chat Assistant", "⚙️ Admin Dashboard", "📊 System Analytics"], label_visibility="collapsed")
    st.divider()

    # Chat Sessions Sidebar Section (for Chat Assistant page)
    if page == "💬 Chat Assistant":
        st.markdown("### 💬 Conversations")
        
        if st.button("➕ New Chat", use_container_width=True, type="primary"):
            st.session_state.current_session_id = None
            st.session_state.messages = []
            st.rerun()
            
        sessions = fetch_user_sessions(st.session_state.token)
        if sessions:
            st.markdown("<div style='margin-top: 0.5rem;'></div>", unsafe_allow_html=True)
            for sess in sessions[:8]:  # Show top 8 recent sessions
                sess_id = sess.get("id")
                sess_title = sess.get("title") or "HR Query"
                if len(sess_title) > 26:
                    sess_title = sess_title[:24] + "..."
                
                is_active = sess_id == st.session_state.current_session_id
                btn_label = f"💬 {sess_title}" if not is_active else f"▶️ {sess_title}"
                
                if st.button(btn_label, key=f"sess_{sess_id}", use_container_width=True):
                    st.session_state.current_session_id = sess_id
                    st.session_state.messages = fetch_session_messages(st.session_state.token, sess_id)
                    st.rerun()
        else:
            st.caption("No past sessions found.")


# ----------------------------
# PAGE 1: CHAT ASSISTANT
# ----------------------------
if page == "💬 Chat Assistant":
    col_header, col_act = st.columns([4, 1])
    with col_header:
        st.markdown('<div class="main-header">💬 HR & Policy AI Assistant</div>', unsafe_allow_html=True)
        st.markdown('<div class="sub-header">Ask questions regarding Payroll, Leave, CLMS, Labour Laws & HR Handbooks</div>', unsafe_allow_html=True)
    with col_act:
        if st.button("🧹 Clear Chat", use_container_width=True):
            st.session_state.messages = []
            st.session_state.current_session_id = None
            st.rerun()

    # Render Chat History
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and msg.get("generation_time"):
                st.markdown(
                    f'<div style="color: #6B7280; font-size: 0.78rem; font-style: italic; margin-top: 0.4rem;">'
                    f'⏱️ Response generated in {msg["generation_time"]:.1f}s</div>',
                    unsafe_allow_html=True
                )
            if msg.get("sources") and not is_insufficient_or_refusal(msg.get("content", "")):
                with st.expander("📚 View Cited HR Sources"):
                    for src in msg["sources"]:
                        st.markdown(f"""
                        <div class="source-card">
                            <span class="source-title">📄 {src.get('document_name')}</span>
                            <span class="source-badge">Page {src.get('page_number', 'N/A')}</span>
                            <span class="source-badge">Section: {src.get('section', 'General')}</span><br/>
                            <span class="source-score">Relevance Score: {src.get('score')}</span>
                            <p style="font-size:0.88rem; color:#E5E7EB; margin-top:0.4rem; line-height:1.4;">
                            "{src.get('snippet')}"
                            </p>
                        </div>
                        """, unsafe_allow_html=True)

    # Display starter prompt chips if chat is empty
    selected_prompt = None
    if not st.session_state.messages:
        st.markdown("##### 💡 Suggested Questions")
        p_col1, p_col2 = st.columns(2)
        with p_col1:
            if st.button("🏖️ How many casual leaves am I entitled to per year?", use_container_width=True):
                selected_prompt = "How many casual leaves am I entitled to per year?"
            if st.button("📜 What is the policy for Maternity & Paternity leave?", use_container_width=True):
                selected_prompt = "What is the policy for Maternity & Paternity leave?"
        with p_col2:
            if st.button("💰 How is overtime pay calculated?", use_container_width=True):
                selected_prompt = "How is overtime pay calculated?"
            if st.button("⚖️ What are the key compliance rules under CLMS?", use_container_width=True):
                selected_prompt = "What are the key compliance rules under CLMS?"

    # Chat Input Box
    prompt_input = st.chat_input("Ask a question about HR policies or employee benefits...")
    prompt = selected_prompt or prompt_input

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        start_time = time.time()

        with st.chat_message("assistant"):
            message_placeholder = st.empty()
            full_response = ""
            sources = []

            headers = {}
            if st.session_state.token:
                headers["Authorization"] = f"Bearer {st.session_state.token}"

            payload = {
                "session_id": st.session_state.current_session_id,
                "question": prompt,
                "company": None,
                "department": None
            }

            with st.spinner("Thinking ... "):
                try:
                    response = requests.post(
                        f"{API_BASE}/chat/stream",
                        json=payload,
                        headers=headers,
                        stream=True,
                        timeout=300
                    )
                    if response.status_code == 200:
                        for line in response.iter_lines():
                            if not line:
                                continue
                            line_str = line.decode("utf-8")
                            if line_str.startswith("data: "):
                                data_str = line_str[6:].strip()
                                if data_str == "[DONE]":
                                    break
                                try:
                                    event = json.loads(data_str)
                                    event_type = event.get("type")
                                    if event_type == "init":
                                        st.session_state.current_session_id = event.get("session_id")
                                    elif event_type == "sources":
                                        sources = event.get("sources", [])
                                    elif event_type == "chunk":
                                        full_response += event.get("content", "")
                                        elapsed = time.time() - start_time
                                        timer_text = f'\n\n<div style="color: #6B7280; font-size: 0.78rem; font-style: italic; margin-top: 0.4rem;">⏱️ Generating: {elapsed:.1f}s</div>'
                                        message_placeholder.markdown(format_response_with_think(full_response) + timer_text, unsafe_allow_html=True)
                                    elif "content" in event:
                                        full_response += event.get("content", "")
                                        elapsed = time.time() - start_time
                                        timer_text = f'\n\n<div style="color: #6B7280; font-size: 0.78rem; font-style: italic; margin-top: 0.4rem;">⏱️ Generating: {elapsed:.1f}s</div>'
                                        message_placeholder.markdown(format_response_with_think(full_response) + timer_text, unsafe_allow_html=True)
                                    elif "session_id" in event:
                                        st.session_state.current_session_id = event.get("session_id")
                                except json.JSONDecodeError:
                                    full_response += data_str
                                    elapsed = time.time() - start_time
                                    timer_text = f'\n\n<div style="color: #6B7280; font-size: 0.78rem; font-style: italic; margin-top: 0.4rem;">⏱️ Generating: {elapsed:.1f}s</div>'
                                    message_placeholder.markdown(format_response_with_think(full_response) + timer_text, unsafe_allow_html=True)

                        generation_time = time.time() - start_time
                        timer_text = f'\n\n<div style="color: #6B7280; font-size: 0.78rem; font-style: italic; margin-top: 0.4rem;">⏱️ Response generated in {generation_time:.1f}s</div>'
                        message_placeholder.markdown(format_response_with_think(full_response) + timer_text, unsafe_allow_html=True)

                        if is_insufficient_or_refusal(full_response):
                            sources = []

                        if sources:
                            with st.expander("📚 View Cited HR Sources"):
                                for src in sources:
                                    st.markdown(f"""
                                    <div class="source-card">
                                        <span class="source-title">📄 {src.get('document_name')}</span>
                                        <span class="source-badge">Page {src.get('page_number', 'N/A')}</span>
                                        <span class="source-badge">Section: {src.get('section', 'General')}</span><br/>
                                        <span class="source-score">Relevance Score: {src.get('score')}</span>
                                        <p style="font-size:0.88rem; color:#E5E7EB; margin-top:0.4rem; line-height:1.4;">
                                        "{src.get('snippet')}"
                                        </p>
                                    </div>
                                    """, unsafe_allow_html=True)

                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": format_response_with_think(full_response),
                            "sources": sources if not is_insufficient_or_refusal(full_response) else [],
                            "generation_time": generation_time
                        })
                        st.rerun()

                    else:
                        st.error(f"Error from server: {response.text}")
                except Exception as e:
                    st.error(f"Failed to connect to backend server: {e}")


# ----------------------------
# PAGE 2: ADMIN DASHBOARD
# ----------------------------
elif page == "⚙️ Admin Dashboard":
    st.markdown('<div class="main-header">⚙️ Document & Knowledge Management</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Upload HR policy handbooks, SOPs, and compliance documents into the vector store.</div>', unsafe_allow_html=True)

    token = st.session_state.get("token") or login_admin()
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    col1, col2 = st.columns([1, 2], gap="large")

    with col1:
        st.subheader("📤 Document Ingestion")
        uploaded_files = st.file_uploader(
            "Upload Documents (PDF, DOCX, XLSX, CSV, HTML, TXT)",
            type=["pdf", "docx", "xlsx", "csv", "html", "txt"],
            accept_multiple_files=True
        )

        upload_company = st.text_input("Target Company", "Global")
        upload_dept = st.text_input("Target Department", "HR")

        if st.button("🚀 Process & Ingest Documents", use_container_width=True, type="primary"):
            if uploaded_files:
                progress_bar = st.progress(0)
                for idx, f in enumerate(uploaded_files):
                    files = {"file": (f.name, f.getvalue(), f.type)}
                    data = {"company": upload_company, "department": upload_dept}
                    with st.spinner(f"Processing ({idx+1}/{len(uploaded_files)}): {f.name}..."):
                        res = requests.post(f"{API_BASE}/documents/upload", files=files, data=data, headers=headers)
                        if res.status_code == 201:
                            st.toast(f"✅ Ingested {f.name}")
                        else:
                            st.error(f"Failed to ingest {f.name}: {res.text}")
                    progress_bar.progress((idx + 1) / len(uploaded_files))
                st.success("All uploads processed!")
                time.sleep(1)
                st.rerun()
            else:
                st.warning("Please select at least one document to upload.")

    with col2:
        st.subheader("📄 Knowledge Base Documents")
        try:
            res = requests.get(f"{API_BASE}/documents/list", headers=headers)
            if res.status_code == 200:
                docs = res.json()
                if docs:
                    search_query = st.text_input("🔍 Search uploaded documents...", "")
                    if search_query:
                        docs = [d for d in docs if search_query.lower() in d.get('filename', '').lower()]

                    for d in docs:
                        with st.container():
                            c1, c2, c3, c4 = st.columns([3, 2, 2, 1])
                            ext = d.get('file_type', 'file').upper()
                            c1.markdown(f"**📄 {d.get('filename')}** `[{ext}]`", help=f"ID: {d.get('id')}")
                            c2.markdown(f"🧩 Chunks: `{d.get('total_chunks')}`")
                            c3.markdown(f"🏢 `{d.get('company')}` / `{d.get('department')}`")
                            if c4.button("🗑️", key=f"del_{d.get('id')}", help="Delete document"):
                                del_res = requests.delete(f"{API_BASE}/documents/{d.get('id')}", headers=headers)
                                if del_res.status_code == 204:
                                    st.toast(f"Deleted {d.get('filename')}")
                                    st.rerun()
                                else:
                                    st.error("Failed to delete document.")
                            st.divider()
                else:
                    st.info("No documents uploaded yet. Upload your first policy handbook above!")
        except Exception as e:
            st.error(f"Error fetching document list: {e}")


# ----------------------------
# PAGE 3: SYSTEM ANALYTICS
# ----------------------------
elif page == "📊 System Analytics":
    st.markdown('<div class="main-header">📊 System Health & Metrics</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Real-time vector store statistics, LLM health, and user metrics</div>', unsafe_allow_html=True)
    
    token = st.session_state.get("token") or login_admin()
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    try:
        res = requests.get(f"{API_BASE}/admin/stats", headers=headers)
        if res.status_code == 200:
            stats = res.json()
            
            # Custom Metric Cards Grid
            m1, m2, m3, m4 = st.columns(4)
            with m1:
                st.markdown(f"""
                <div class="stat-card">
                    <div class="stat-val">{stats.get("total_documents", 0)}</div>
                    <div class="stat-lbl">Total Documents</div>
                </div>
                """, unsafe_allow_html=True)
            with m2:
                st.markdown(f"""
                <div class="stat-card">
                    <div class="stat-val">{stats.get("total_chunks", 0)}</div>
                    <div class="stat-lbl">Vector Chunks</div>
                </div>
                """, unsafe_allow_html=True)
            with m3:
                st.markdown(f"""
                <div class="stat-card">
                    <div class="stat-val">{stats.get("total_chat_sessions", 0)}</div>
                    <div class="stat-lbl">Chat Sessions</div>
                </div>
                """, unsafe_allow_html=True)
            with m4:
                st.markdown(f"""
                <div class="stat-card">
                    <div class="stat-val">{stats.get("total_messages", 0)}</div>
                    <div class="stat-lbl">Total Messages</div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("<div style='margin-top: 2rem;'></div>", unsafe_allow_html=True)
            
            c1, c2 = st.columns(2)
            with c1:
                st.markdown(f"""
                <div style="background: #111827; border: 1px solid #1F2937; padding: 1.2rem; border-radius: 10px;">
                    <h4 style="color: #60A5FA; margin-top: 0;">⚡ Vector Database</h4>
                    <p style="margin: 0; font-size: 1.1rem; font-weight: 600;">Provider: <code>{stats.get('vector_store_type', 'CHROMADB').upper()}</code></p>
                </div>
                """, unsafe_allow_html=True)
            with c2:
                st.markdown(f"""
                <div style="background: #111827; border: 1px solid #1F2937; padding: 1.2rem; border-radius: 10px;">
                    <h4 style="color: #38BDF8; margin-top: 0;">🧠 LLM Model</h4>
                    <p style="margin: 0; font-size: 1.1rem; font-weight: 600;">Model: <code>{stats.get('llm_model', 'qwen3:8b')}</code></p>
                </div>
                """, unsafe_allow_html=True)

            st.divider()
            
            # User Directory Section
            st.markdown("### 👥 System Users Overview")
            u_res = requests.get(f"{API_BASE}/admin/users", headers=headers)
            if u_res.status_code == 200:
                users = u_res.json()
                if users:
                    user_data = []
                    for u in users:
                        user_data.append({
                            "ID": u.get("id"),
                            "Email": u.get("email"),
                            "Full Name": u.get("full_name"),
                            "Role": u.get("role", "employee").upper(),
                            "Active": "✅ Yes" if u.get("is_active") else "❌ No",
                            "Created At": u.get("created_at")[:10] if u.get("created_at") else "N/A"
                        })
                    st.dataframe(user_data, use_container_width=True)
                else:
                    st.caption("No registered users found.")
            else:
                st.caption("Unable to fetch user list.")
                
        else:
            st.error("Admin access required to view system stats.")
    except Exception as e:
        st.error(f"Could not load analytics: {e}")
