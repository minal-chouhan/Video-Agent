import streamlit as st
from dotenv import load_dotenv
import tempfile
import os
import time
load_dotenv()
from utils.audio_processor import process_input
from core.transcriber import transcribe_all
from core.summarize import summarize, generate_title
from core.extractor import extract_action_items, extract_key_decisions, extract_questions
from core.rag_engine import build_rag_chain, ask_question



# ----------------------------------------------------------------------
# Page config
# ----------------------------------------------------------------------
st.set_page_config(
    page_title="AI Meeting Assistant",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------------------------------------------------
# Minimal custom styling
# ----------------------------------------------------------------------
st.markdown(
    """
    <style>
    .block-container { padding-top: 2rem; }
    .stChatMessage { border-radius: 12px; }
    .metric-card {
        background: #f7f7f9;
        border: 1px solid #e6e6e9;
        border-radius: 12px;
        padding: 1rem 1.25rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ----------------------------------------------------------------------
# Session state
# ----------------------------------------------------------------------
defaults = {
    "result": None,
    "processing": False,
    "chat_history": [],  # list of {"role": ..., "content": ...}
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


def reset_session():
    st.session_state.result = None
    st.session_state.chat_history = []


# ----------------------------------------------------------------------
# Sidebar — inputs
# ----------------------------------------------------------------------
with st.sidebar:
    st.title("🎙️ Meeting Assistant")
    st.caption("Transcribe → Summarize → Chat with your meeting/video")

    st.divider()

    input_mode = st.radio("Source type", ["YouTube URL", "Upload file"], horizontal=False)

    source = None
    uploaded_file = None

    if input_mode == "YouTube URL":
        source = st.text_input("YouTube URL", placeholder="https://youtube.com/watch?v=...")
    else:
        uploaded_file = st.file_uploader(
            "Upload audio/video file",
            type=["mp3", "wav", "m4a", "mp4", "mov", "mkv"],
        )

    language = st.selectbox("Language", ["english", "hinglish"], index=0)

    st.divider()

    run_btn = st.button("🚀 Run Pipeline", type="primary", use_container_width=True)
    clear_btn = st.button("🗑️ Clear Session", use_container_width=True)

    if clear_btn:
        reset_session()
        st.rerun()

    st.divider()
    st.caption("Made with Streamlit • Whisper • LangChain • ChromaDB")

# ----------------------------------------------------------------------
# Pipeline execution
# ----------------------------------------------------------------------
def resolve_source():
    """Return a usable source path/URL, saving uploaded file to disk if needed."""
    if input_mode == "YouTube URL":
        if not source or not source.strip():
            return None
        return source.strip()
    else:
        if uploaded_file is None:
            return None
        suffix = os.path.splitext(uploaded_file.name)[1]
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        tmp.write(uploaded_file.read())
        tmp.close()
        return tmp.name


if run_btn:
    resolved_source = resolve_source()
    if not resolved_source:
        st.sidebar.error("Please provide a YouTube URL or upload a file first.")
    else:
        reset_session()
        st.session_state.processing = True

        progress = st.progress(0, text="Starting pipeline...")
        status = st.empty()

        try:
            status.info("🔊 Processing audio input...")
            progress.progress(15, text="Extracting/processing audio chunks...")
            chunks = process_input(resolved_source)

            status.info("📝 Transcribing (Whisper)...")
            progress.progress(35, text="Transcribing audio...")
            transcript = transcribe_all(chunks, language)

            status.info("🏷️ Generating title...")
            progress.progress(50, text="Generating title...")
            title = generate_title(transcript)

            status.info("📋 Summarizing transcript...")
            progress.progress(65, text="Summarizing...")
            summary = summarize(transcript)

            status.info("✅ Extracting action items, decisions, questions...")
            progress.progress(80, text="Extracting insights...")
            action_items = extract_action_items(transcript)
            decisions = extract_key_decisions(transcript)
            questions = extract_questions(transcript)

            status.info("🔗 Building RAG index for chat...")
            progress.progress(92, text="Building RAG chain...")
            rag_chain = build_rag_chain(transcript)

            progress.progress(100, text="Done!")
            time.sleep(0.3)
            status.empty()
            progress.empty()

            st.session_state.result = {
                "title": title,
                "transcript": transcript,
                "summary": summary,
                "action_items": action_items,
                "key_decisions": decisions,
                "open_questions": questions,
                "rag_chain": rag_chain,
            }
            st.success("Pipeline completed successfully!")

        except Exception as e:
            progress.empty()
            status.empty()
            st.error(f"Pipeline failed: {e}")
        finally:
            st.session_state.processing = False
            # Clean up temp file if one was created
            if input_mode == "Upload file" and resolved_source and os.path.exists(resolved_source):
                try:
                    os.remove(resolved_source)
                except OSError:
                    pass

# ----------------------------------------------------------------------
# Main area
# ----------------------------------------------------------------------
result = st.session_state.result

if result is None:
    st.title("🎙️ AI Meeting Assistant")
    st.write(
        "Provide a YouTube URL or upload an audio/video file in the sidebar, "
        "then click **Run Pipeline** to get a transcript, summary, action items, "
        "and an interactive chat over your meeting content."
    )
    st.info("No results yet — run the pipeline from the sidebar to get started.")
else:
    st.title(f"📌 {result['title']}")

    tab_summary, tab_transcript, tab_chat = st.tabs(
        ["📋 Summary & Insights", "📄 Full Transcript", "💬 Chat"]
    )

    # ---------------- Summary tab ----------------
    with tab_summary:
        st.subheader("Summary")
        st.markdown(result["summary"])

        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("#### ✅ Action Items")
            items = result["action_items"]
            if isinstance(items, (list, tuple)):
                for it in items:
                    st.markdown(f"- {it}")
            else:
                st.markdown(items)

        with col2:
            st.markdown("#### 🔑 Key Decisions")
            decisions = result["key_decisions"]
            if isinstance(decisions, (list, tuple)):
                for d in decisions:
                    st.markdown(f"- {d}")
            else:
                st.markdown(decisions)

        with col3:
            st.markdown("#### ❓ Open Questions")
            questions = result["open_questions"]
            if isinstance(questions, (list, tuple)):
                for q in questions:
                    st.markdown(f"- {q}")
            else:
                st.markdown(questions)

        st.divider()
        dl_col1, dl_col2 = st.columns(2)
        with dl_col1:
            full_text_report = (
                f"Title: {result['title']}\n\n"
                f"Summary:\n{result['summary']}\n\n"
                f"Action Items:\n{result['action_items']}\n\n"
                f"Key Decisions:\n{result['key_decisions']}\n\n"
                f"Open Questions:\n{result['open_questions']}\n"
            )
            st.download_button(
                "⬇️ Download Summary Report (.txt)",
                data=full_text_report,
                file_name=f"{result['title'][:50] or 'meeting'}_summary.txt",
                mime="text/plain",
                use_container_width=True,
            )
        with dl_col2:
            st.download_button(
                "⬇️ Download Transcript (.txt)",
                data=result["transcript"],
                file_name=f"{result['title'][:50] or 'meeting'}_transcript.txt",
                mime="text/plain",
                use_container_width=True,
            )

    # ---------------- Transcript tab ----------------
    with tab_transcript:
        st.subheader("Full Transcript")
        st.text_area("Transcript", result["transcript"], height=500, label_visibility="collapsed")

    # ---------------- Chat tab ----------------
    with tab_chat:
        st.subheader("💬 Chat with your meeting")

        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        user_q = st.chat_input("Ask something about this meeting...")
        if user_q:
            st.session_state.chat_history.append({"role": "user", "content": user_q})
            with st.chat_message("user"):
                st.markdown(user_q)

            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    try:
                        answer = ask_question(result["rag_chain"], user_q)
                    except Exception as e:
                        answer = f"⚠️ Error answering question: {e}"
                st.markdown(answer)

            st.session_state.chat_history.append({"role": "assistant", "content": answer})
