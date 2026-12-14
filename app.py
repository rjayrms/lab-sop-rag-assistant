# app.py
from datetime import datetime
from typing import Any, Dict
import requests
import streamlit as st

# --- Constants ---
BACKEND_URL = "http://127.0.0.1:8000"
ASK_ENDPOINT = f"{BACKEND_URL}/ask"
HEALTH_ENDPOINT = f"{BACKEND_URL}/health"
HEALTH_TIMEOUT = 5
INFERENCE_TIMEOUT = 120  # Local gemma4:12b can take 15-45s on cold start

# --- Page Config (Must be first Streamlit call) ---
st.set_page_config(page_title="cGMP QC Lab Troubleshooter", layout="wide")

# --- Session State Initialization ---
if "messages" not in st.session_state:
    st.session_state.messages = []
if "top_k" not in st.session_state:
    st.session_state.top_k = 3
if "last_health_check" not in st.session_state:
    st.session_state.last_health_check = None


# --- Helper Functions ---
def fetch_health() -> Dict[str, Any]:
    """Fetches the health status from the backend without duplicate UI alerts."""
    try:
        response = requests.get(HEALTH_ENDPOINT, timeout=HEALTH_TIMEOUT)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"status": "offline", "error": str(e)}


def format_troubleshooting_response(result: Dict[str, Any]) -> str:
    """Formats structured TroubleshootingResponse fields cleanly into Markdown."""
    sections = []

    if result.get("summary"):
        sections.append(f"### Diagnostic Summary\n{result['summary']}")

    if result.get("root_cause"):
        sections.append(f"### Probable Root Cause\n{result['root_cause']}")

    # Support either 'steps' or 'corrective_actions' depending on your Pydantic model
    steps = result.get("steps") or result.get("corrective_actions") or []
    if steps:
        formatted_steps = "\n".join(
            f"{idx}. {step}" for idx, step in enumerate(steps, start=1)
        )
        sections.append(f"### Corrective Action Steps\n{formatted_steps}")

    warnings = result.get("warnings") or result.get("safety_warnings")
    if warnings:
        if isinstance(warnings, list):
            warnings = "\n".join(f"- {w}" for w in warnings)
        sections.append(f"### ⚠️ cGMP / Safety Precautions\n{warnings}")

    return "\n\n".join(sections) if sections else "No troubleshooting details returned."


def render_citations(metadata: Dict[str, Any]) -> None:
    """Renders grounding alerts and expandable SOP citation cards."""
    if not metadata.get("is_grounded", True):
        st.warning(
            "⚠️ **Out-of-Scope / Ungrounded:** This response is not directly supported by approved SOPs."
        )

    citations = metadata.get("citations", [])
    if citations:
        with st.expander(f"📄 Source Citations ({len(citations)})", expanded=False):
            for idx, citation in enumerate(citations, start=1):
                sop_id = citation.get("sop_id", "Unknown")
                title = citation.get("title", "Untitled SOP")
                section = citation.get("section", "General")
                st.markdown(f"**{idx}. `{sop_id}` — {title}** *(Section: {section})*")
                if citation.get("snippet") or citation.get("text"):
                    snippet = citation.get("snippet") or citation.get("text")
                    st.caption(snippet)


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
    is_healthy = health_status.get("status") in ("healthy", "ok")
    status_icon = "🟢" if is_healthy else "🔴"
    st.markdown(f"{status_icon} **Backend Status:** `{health_status.get('status', 'offline')}`")

    if not is_healthy:
        st.caption("Start backend: `uvicorn src.api:app --reload`")

    st.divider()

    st.session_state.top_k = st.slider(
        "Top-K Retrieved SOPs:",
        min_value=1,
        max_value=10,
        value=st.session_state.top_k,
        help="Number of top relevant SOP sections to retrieve.",
    )

    if st.button("🗑️ Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# --- Main Chat Area ---
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and message.get("metadata"):
            render_citations(message["metadata"])

# --- User Input ---
if prompt := st.chat_input("Describe the instrument issue or error code..."):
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

        with st.spinner("Retrieving SOPs and generating grounded steps..."):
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
                        "is_grounded": result.get("is_grounded", True),
                    }
                    st.markdown(full_response)
                    render_citations(metadata)

                elif response.status_code in (400, 422):
                    detail = response.json().get("detail", "Please check your query input.")
                    full_response = f"❌ **Query Validation Error:** {detail}"
                    st.error(full_response)

                else:
                    full_response = f"❌ **Backend Error ({response.status_code}):** {response.text}"
                    st.error(full_response)

            except requests.exceptions.Timeout:
                full_response = (
                    f"❌ **Timeout Error:** Local model exceeded {INFERENCE_TIMEOUT}s. "
                    "Check if `gemma4:12b` is loaded in Ollama."
                )
                st.error(full_response)

            except requests.exceptions.RequestException:
                full_response = (
                    "❌ **Connection Error:** Failed to reach FastAPI at `http://127.0.0.1:8000`. "
                    "Ensure `uvicorn src.api:app` is running."
                )
                st.error(full_response)

            except Exception as e:
                full_response = f"❌ **Unexpected Error:** {e}"
                st.error(full_response)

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
    st.subheader("💾 Export Audit Log")

    def generate_markdown() -> str:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        md_lines = [
            "# cGMP QC Lab Troubleshooting Session\n",
            f"*Exported: {timestamp}*\n\n",
        ]
        for message in st.session_state.messages:
            role = "Analyst" if message["role"] == "user" else "SOP Assistant"
            md_lines.append(f"## {role}\n{message['content']}\n\n")

            if message["role"] == "assistant" and message.get("metadata"):
                meta = message["metadata"]
                if not meta.get("is_grounded", True):
                    md_lines.append(
                        "> ⚠️ **Warning:** Response was not directly supported by approved SOPs.\n\n"
                    )
                if meta.get("citations"):
                    md_lines.append("### Source Citations\n")
                    for c in meta["citations"]:
                        md_lines.append(
                            f"- **{c.get('sop_id', 'Unknown')}** — {c.get('title', 'Unknown')} "
                            f"(Section: {c.get('section', 'Unknown')})\n"
                        )
                    md_lines.append("\n")
        return "".join(md_lines)

    st.download_button(
        label="📥 Download Q&A Audit Log (.md)",
        data=generate_markdown(),
        file_name=f"sop_troubleshooting_{datetime.now().strftime('%Y%m%d_%H%M')}.md",
        mime="text/markdown",
    )
