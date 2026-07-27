import json
import requests
import streamlit as st

st.set_page_config(
    page_title="HRMS & Policy AI Assistant",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_BASE = "http://localhost:8000/api/v1"

# Custom Styling
st.markdown("""
<style>
    .main-header { font-size: 2.2rem; font-weight: 700; color: #1E293B; margin-bottom: 0.5rem; }
    .sub-header { font-size: 1.1rem; color: #64748B; margin-bottom: 2rem; }
    .source-card { background-color: #0F172A; border: 1px solid #1E293B; border-left: 4px solid #3B82F6; padding: 0.8rem; margin: 0.5rem 0; border-radius: 6px; color: #F1F5F9; }
    .metric-container { background: #FFFFFF; border: 1px solid #E2E8F0; padding: 1rem; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }
</style>
""", unsafe_allow_html=True)


def check_backend_health():
    try:
        r = requests.get("http://localhost:8000/health", timeout=2)
        return r.status_code == 200, r.json() if r.status_code == 200 else {}
    except Exception:
        return False, {}


def login_admin():
    r = requests.post(f"{API_BASE}/auth/login", json={"email": "admin@hrms.com", "password": "admin123"})
    if r.status_code == 200:
        return r.json().get("access_token")
    return None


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


# Sidebar Navigation
is_healthy, health_info = check_backend_health()

with st.sidebar:
    st.title("🏢 HRMS RAG AI")
    if is_healthy:
        st.success(f"● Backend Online ({health_info.get('llm_model')})")
    else:
        st.error("● Backend Offline (Start main.py)")

    page = st.radio("Navigation", ["💬 Chat Assistant", "⚙️ Admin Dashboard", "📊 System Analytics"])
    st.divider()

    st.markdown("### Metadata Filter")
    selected_company = st.selectbox("Company", ["All", "Global", "Acme Corp", "TechCorp"], index=0)
    selected_dept = st.selectbox("Department", ["All", "HR", "Payroll", "Legal", "Engineering"], index=0)

    company_filter = None if selected_company == "All" else selected_company
    dept_filter = None if selected_dept == "All" else selected_dept


if page == "💬 Chat Assistant":
    st.markdown('<div class="main-header">💬 HR & Policy AI Assistant</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Ask questions regarding Payroll, Leave, CLMS, Labour Laws & Handbooks</div>', unsafe_allow_html=True)

    if "token" not in st.session_state:
        st.session_state.token = login_admin()

    if "messages" not in st.session_state:
        st.session_state.messages = []

    if "current_session_id" not in st.session_state:
        st.session_state.current_session_id = None

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and msg.get("generation_time"):
                st.markdown(f'<div style="color: #64748b; font-size: 0.78rem; font-style: italic; margin-top: 0.4rem;">⏱️ Response generated in {msg["generation_time"]:.1f}s</div>', unsafe_allow_html=True)
            if msg.get("sources"):
                with st.expander("📚 View Cited HR Sources"):
                    for src in msg["sources"]:
                        st.markdown(f"""<div class="source-card">
<span style="color:#38BDF8; font-weight:bold;">📄 {src.get('document_name')}</span> (Page {src.get('page_number', 'N/A')}, Section: {src.get('section', 'General')})<br/>
<em style="color:#94A3B8; font-size:0.85rem;">Relevance Score: {src.get('score')}</em><br/>
<p style="font-size:0.9rem; color:#E2E8F0; margin-top:0.4rem; line-height:1.4;">"{src.get('snippet')}"</p>
</div>""", unsafe_allow_html=True)

    # Chat Input
    if prompt := st.chat_input("How many casual leaves am I entitled to per year?"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        import time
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
                "company": company_filter,
                "department": dept_filter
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
                                        timer_text = f'\n\n<div style="color: #64748b; font-size: 0.78rem; font-style: italic; margin-top: 0.4rem;">⏱️ Generating: {elapsed:.1f}s</div>'
                                        message_placeholder.markdown(format_response_with_think(full_response) + timer_text, unsafe_allow_html=True)
                                    elif "content" in event:
                                        full_response += event.get("content", "")
                                        elapsed = time.time() - start_time
                                        timer_text = f'\n\n<div style="color: #64748b; font-size: 0.78rem; font-style: italic; margin-top: 0.4rem;">⏱️ Generating: {elapsed:.1f}s</div>'
                                        message_placeholder.markdown(format_response_with_think(full_response) + timer_text, unsafe_allow_html=True)
                                    elif "session_id" in event:
                                        st.session_state.current_session_id = event.get("session_id")
                                except json.JSONDecodeError:
                                    full_response += data_str
                                    elapsed = time.time() - start_time
                                    timer_text = f'\n\n<div style="color: #64748b; font-size: 0.78rem; font-style: italic; margin-top: 0.4rem;">⏱️ Generating: {elapsed:.1f}s</div>'
                                    message_placeholder.markdown(format_response_with_think(full_response) + timer_text, unsafe_allow_html=True)

                        generation_time = time.time() - start_time
                        timer_text = f'\n\n<div style="color: #64748b; font-size: 0.78rem; font-style: italic; margin-top: 0.4rem;">⏱️ Response generated in {generation_time:.1f}s</div>'
                        message_placeholder.markdown(format_response_with_think(full_response) + timer_text, unsafe_allow_html=True)

                        if sources:
                            with st.expander("📚 View Cited HR Sources"):
                                for src in sources:
                                    st.markdown(f"""<div class="source-card">
<span style="color:#38BDF8; font-weight:bold;">📄 {src.get('document_name')}</span> (Page {src.get('page_number', 'N/A')}, Section: {src.get('section', 'General')})<br/>
<em style="color:#94A3B8; font-size:0.85rem;">Relevance Score: {src.get('score')}</em><br/>
<p style="font-size:0.9rem; color:#E2E8F0; margin-top:0.4rem; line-height:1.4;">"{src.get('snippet')}"</p>
</div>""", unsafe_allow_html=True)

                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": format_response_with_think(full_response),
                            "sources": sources,
                            "generation_time": generation_time
                        })

                    else:
                        st.error(f"Error from server: {response.text}")
                except Exception as e:
                    st.error(f"Failed to connect to backend server: {e}")


elif page == "⚙️ Admin Dashboard":
    st.markdown('<div class="main-header">⚙️ Document & Knowledge Management</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Upload HR policy handbooks, SOPs, and compliance documents into the vector store.</div>', unsafe_allow_html=True)

    token = st.session_state.get("token") or login_admin()
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    col1, col2 = st.columns([1, 2])

    with col1:
        st.subheader("📤 Document Ingestion")
        uploaded_files = st.file_uploader(
            "Upload Documents (PDF, DOCX, XLSX, CSV, HTML, TXT)",
            type=["pdf", "docx", "xlsx", "csv", "html", "txt"],
            accept_multiple_files=True
        )

        upload_company = st.text_input("Target Company", "Global")
        upload_dept = st.text_input("Target Department", "HR")

        if st.button("🚀 Process & Ingest Documents", use_container_width=True):
            if uploaded_files:
                for f in uploaded_files:
                    files = {"file": (f.name, f.getvalue(), f.type)}
                    data = {"company": upload_company, "department": upload_dept}
                    with st.spinner(f"Processing {f.name}..."):
                        res = requests.post(f"{API_BASE}/documents/upload", files=files, data=data, headers=headers)
                        if res.status_code == 201:
                            st.success(f"Successfully ingested {f.name}!")
                        else:
                            st.error(f"Failed to ingest {f.name}: {res.text}")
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
                    for d in docs:
                        with st.container():
                            c1, c2, c3, c4 = st.columns([3, 2, 2, 1])
                            c1.markdown(f"**{d.get('filename')}** ({d.get('file_type').upper()})")
                            c2.markdown(f"Chunks: `{d.get('total_chunks')}`")
                            c3.markdown(f"Dept: `{d.get('department')}`")
                            if c4.button("🗑️", key=f"del_{d.get('id')}"):
                                del_res = requests.delete(f"{API_BASE}/documents/{d.get('id')}", headers=headers)
                                if del_res.status_code == 204:
                                    st.toast(f"Deleted {d.get('filename')}")
                                    st.rerun()
                else:
                    st.info("No documents uploaded yet. Upload your first PDF/DOCX policy file!")
        except Exception as e:
            st.error(f"Error fetching document list: {e}")


elif page == "📊 System Analytics":
    st.markdown('<div class="main-header">📊 System Health & Metrics</div>', unsafe_allow_html=True)
    
    token = st.session_state.get("token") or login_admin()
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    try:
        res = requests.get(f"{API_BASE}/admin/stats", headers=headers)
        if res.status_code == 200:
            stats = res.json()
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Total Documents", stats.get("total_documents"))
            m2.metric("Vector Chunks", stats.get("total_chunks"))
            m3.metric("Chat Sessions", stats.get("total_chat_sessions"))
            m4.metric("Total Messages", stats.get("total_messages"))

            st.divider()
            c1, c2 = st.columns(2)
            with c1:
                st.info(f"**Vector Store Provider:** `{stats.get('vector_store_type').upper()}`")
            with c2:
                st.info(f"**LLM Model:** `{stats.get('llm_model')}`")
        else:
            st.error("Admin access required to view system stats.")
    except Exception as e:
        st.error(f"Could not load analytics: {e}")
