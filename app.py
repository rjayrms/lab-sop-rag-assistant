import streamlit as st
import requests
from datetime import datetime
from typing import Dict, Any, List
import json
import csv
from io import StringIO

# --- Constants ---
BACKEND_URL = "http://127.0.0.1:8000"
ASK_ENDPOINT = f"{BACKEND_URL}/ask"
UPLOAD_ENDPOINT = f"{BACKEND_URL}/upload"
HEALTH_ENDPOINT = f"{BACKEND_URL}/health"
AUDITS_ENDPOINT = f"{BACKEND_URL}/audits"
HEALTH_TIMEOUT = 5
INFERENCE_TIMEOUT = 120

# --- Page Config ---
st.set_page_config(
    page_title="cGMP QC Lab Troubleshooter",
    page_icon="🧪",
    layout="wide",
)

# --- Session State Initialization ---
if "messages" not in st.session_state:
    st.session_state.messages = []
if "top_k" not in st.session_state:
    st.session_state.top_k = 3
if "last_health_check" not in st.session_state:
    st.session_state.last_health_check = None
if "audit_log" not in st.session_state:
    st.session_state.audit_log = []

# --- Helper Functions ---
def fetch_health() -> Dict[str, Any]:
    """Fetches the health status from the backend."""
    try:
        response = requests.get(HEALTH_ENDPOINT, timeout=HEALTH_TIMEOUT)
        response.raise_for_status()
        return response.json()
    except Exception:
        return {"status": "offline"}

def fetch_recent_audits(limit: int = 25) -> List[Dict[str, Any]]:
    """Fetches recent audit logs from the backend API for compliance review."""
    try:
        response = requests.get(AUDITS_ENDPOINT, params={"limit": limit}, timeout=HEALTH_TIMEOUT)
        response.raise_for_status()
        return response.json().get("audits", [])
    except requests.exceptions.RequestException:
        st.warning("Could not fetch audit logs: Connection error or timeout.")
        return []

def format_troubleshooting_response(result: Dict[str, Any]) -> str:
    """Formats summary and ordered troubleshooting_steps into clean Markdown."""
    sections = []

    if result.get("summary"):
        sections.append(f"### Diagnostic Summary\n{result['summary']}")

    steps = result.get("troubleshooting_steps") or []
    if steps:
        numbered_steps = "\n".join(
            f"{idx}. {step.lstrip('0123456789. ')}" for idx, step in enumerate(steps, start=1)
        )
        sections.append(f"### Step-by-Step Procedure\n{numbered_steps}")

    return "\n\n".join(sections) if sections else "No troubleshooting details returned."

def render_metadata(metadata: Dict[str, Any]) -> None:
    """Renders grounding warning and expandable SOP citation cards."""
    if not metadata.get("is_grounded", True):
        st.warning("⚠️ **Warning:** The response is not directly supported by approved SOPs.")

    citations = metadata.get("citations", [])
    if citations:
        with st.expander(f"📄 Source Citations ({len(citations)})", expanded=False):
            for idx, citation in enumerate(citations):
                st.markdown(f"**SOP ID:** `{citation.get('sop_id', 'Unknown')}`")
                st.markdown(f"**Title:** {citation.get('title', 'Unknown')}")
                st.markdown(f"**Section:** {citation.get('section', 'Unknown')}")
                if idx < len(citations) - 1:
                    st.divider()

# --- Header ---
st.title("🧪 cGMP QC Lab Troubleshooter")
st.caption("Local Air-Gapped RAG • Ollama (`gemma4:12b` + `nomic-embed-text`) • ChromaDB")

# --- Sidebar ---
with st.sidebar:
    st.header("⚙️ Configuration")

    if st.button("🔄 Refresh Health", use_container_width=True):
        st.session_state.last_health_check = datetime.now()
        st.rerun()

    health_status = fetch_health()
    is_healthy = health_status.get("status") == "healthy"
    status_color = "🟢" if is_healthy else "🔴"
    st.markdown(f"{status_color} **Backend Status:** {health_status.get('status', 'Unknown')}")

    st.session_state.top_k = st.slider(
        "Top-K Retrieved SOPs:",
        min_value=1,
        max_value=10,
        value=st.session_state.top_k,
        help="Number of top relevant SOP sections to retrieve.",
    )

    if st.button("🗑️ Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.session_state.audit_log = []
        st.rerun()

    # --- Upload New SOP ---
    with st.expander("📤 Upload New SOP", expanded=False):
        uploaded_file = st.file_uploader(
            "Choose a .md, .pdf, or .docx file",
            type=["md", "pdf", "docx"],
            accept_multiple_files=False,
        )

        if uploaded_file is not None:
            sop_id = st.text_input("SOP ID (optional)")
            title = st.text_input("Title (optional)")
            instrument = st.text_input("Instrument (optional)")
            effective_date = st.text_input("Effective Date (optional)")

            if st.button("Index SOP", use_container_width=True):
                with st.spinner(f"Uploading and indexing {uploaded_file.name}..."):
                    try:
                        files = {
                            "file": (
                                uploaded_file.name,
                                uploaded_file.getvalue(),
                                uploaded_file.type or "application/octet-stream",
                            )
                        }
                        data = {
                            k: v.strip()
                            for k, v in {
                                "sop_id": sop_id,
                                "title": title,
                                "instrument": instrument,
                                "effective_date": effective_date,
                            }.items()
                            if v and v.strip()
                        }

                        response = requests.post(
                            UPLOAD_ENDPOINT,
                            files=files,
                            data=data,
                            timeout=INFERENCE_TIMEOUT,
                        )

                        if response.status_code == 200:
                            result = response.json()
                            st.success(
                                f"✅ Successfully indexed **{result.get('sop_id', '')}** ({result['chunks_indexed']} chunks) from `{result['filename']}`"
                            )
                        else:
                            st.error(f"❌ Upload failed ({response.status_code}): {response.text}")
                    except requests.exceptions.Timeout:
                        st.error(f"❌ **Timeout Error:** Local model exceeded {INFERENCE_TIMEOUT}s.")
                    except requests.exceptions.RequestException as e:
                        st.error(f"❌ **Connection Error:** Failed to connect to backend. Ensure Uvicorn is running. ({str(e)})")
                    except Exception as e:
                        st.error(f"❌ **Unexpected Error:** {str(e)}")

    # --- Audit Log Viewer Section ---
    with st.expander("📋 21 CFR Part 11 Query Audit Log", expanded=False):
        if st.button("🔄 Refresh Audit Log", use_container_width=True):
            with st.spinner("Fetching audit logs..."):
                audits = fetch_recent_audits(limit=25)
                st.session_state.audit_log = audits
                st.success(f"✅ Loaded {len(audits)} audit records.")

        if st.session_state.audit_log:
            st.markdown("#### Recent Audit Records")

            # Prepare data for display as a list of dicts
            table_data = []
            for audit in st.session_state.audit_log:
                # Truncate long queries for display
                query_display = audit.get("query", "")[:50] + ("..." if len(audit.get("query", "")) > 50 else "")
                
                table_data.append(
                    {
                        "ID": audit.get("id", ""),
                        "Timestamp (UTC)": audit.get("timestamp_utc", ""),
                        "Query": query_display,
                        "Grounded": "✅" if audit.get("is_grounded") else "❌",
                        "SOP IDs": ", ".join(audit.get("retrieved_sop_ids", [])),
                        "Latency (ms)": audit.get("inference_latency_ms", ""),
                    }
                )

            st.table(table_data)

            # CSV Download Button
            csv_buffer = StringIO()
            writer = csv.writer(csv_buffer)
            # Header
            writer.writerow(
                [
                    "ID",
                    "Timestamp (UTC)",
                    "Query",
                    "Is Grounded",
                    "SOP IDs",
                    "Latency (ms)",
                    "Chunk IDs",
                    "Citations",
                ]
            )
            # Rows
            for audit in st.session_state.audit_log:
                writer.writerow(
                    [
                        audit.get("id", ""),
                        audit.get("timestamp_utc", ""),
                        audit.get("query", ""),
                        str(audit.get("is_grounded")),
                        ", ".join(audit.get("retrieved_sop_ids", [])),
                        audit.get("inference_latency_ms", ""),
                        json.dumps(audit.get("retrieved_chunk_ids", [])),
                        json.dumps(audit.get("citations", [])),
                    ]
                )

            st.download_button(
                label="📥 Download Audit Log (.csv)",
                data=csv_buffer.getvalue(),
                file_name=f"audit_log_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                mime="text/csv",
            )

# --- Main Chat Area ---
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and "metadata" in message:
            render_metadata(message["metadata"])

# --- Accept User Input ---
if prompt := st.chat_input("Enter your troubleshooting question..."):
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    payload = {
        "query": prompt,
        "top_k": st.session_state.top_k,
    }

    with st.chat_message("assistant"):
        full_response = ""
        metadata: Dict[str, Any] = {"citations": [], "is_grounded": True}

        with st.spinner("Retrieving SOPs and generating step-by-step procedures..."):
            try:
                response = requests.post(
                    ASK_ENDPOINT,
                    json=payload,
                    timeout=INFERENCE_TIMEOUT,
                )

                if response.status_code == 200:
                    result = response.json()
                    full_response = format_troubleshooting_response(result)
                    metadata = {
                        "citations": result.get("citations", []),
                        "is_grounded": result.get("is_grounded", False),
                    }
                    st.markdown(full_response)
                    render_metadata(metadata)

                elif response.status_code == 400:
                    st.error("❌ **Query Error:** Please ensure your question is not empty.")
                    full_response = "Query Error"
                else:
                    st.error(f"❌ **Backend Error:** {response.status_code} - {response.text}")
                    full_response = f"Backend Error: {response.status_code}"

            except requests.exceptions.Timeout:
                st.error(f"❌ **Timeout Error:** Local model exceeded {INFERENCE_TIMEOUT}s.")
                full_response = "Timeout Error"
            except requests.exceptions.RequestException:
                st.error("❌ **Connection Error:** Failed to connect to backend. Ensure Uvicorn is running.")
                full_response = "Connection Error"
            except Exception as e:
                st.error(f"❌ **Unexpected Error:** {str(e)}")
                full_response = "Unexpected Error"

        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": full_response,
                "metadata": metadata,
            }
        )

# --- Markdown Export ---
if st.session_state.messages:
    st.markdown("---")
    st.subheader("💾 Export Session")

    def generate_markdown() -> str:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        md_lines = [
            "# cGMP QC Lab Troubleshooting Session\n",
            f"*Exported: {timestamp}*\n\n",
        ]
        for message in st.session_state.messages:
            role = "Analyst" if message["role"] == "user" else "SOP Assistant"
            md_lines.append(f"## {role}\n")
            md_lines.append(f"{message['content']}\n\n")
            if message["role"] == "assistant" and "metadata" in message:
                metadata = message["metadata"]
                if metadata.get("citations"):
                    md_lines.append("### Source Citations\n")
                    for citation in metadata["citations"]:
                        sop_id = citation.get("sop_id", "Unknown")
                        title = citation.get("title", "Unknown")
                        section = citation.get("section", "Unknown")
                        md_lines.append(f"- **{sop_id}** — {title} (Section: {section})\n")
                    md_lines.append("\n")
                if not metadata.get("is_grounded", True):
                    md_lines.append("> ⚠️ **Warning:** Response was not directly supported by approved SOPs.\n\n")
        return "".join(md_lines)

    st.download_button(
        label="📥 Download Q&A Audit Log (.md)",
        data=generate_markdown(),
        file_name=f"sop_troubleshooting_{datetime.now().strftime('%Y%m%d_%H%M')}.md",
        mime="text/markdown",
    )