import streamlit as st
import fitz  # PyMuPDF
import anthropic
import json

# ── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Research Paper AI Assistant",
    page_icon="🔬",
    layout="wide",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

* { font-family: 'Inter', sans-serif; }

section[data-testid="stSidebar"] { display: none; }

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1100px;
}

.header-box {
    background: linear-gradient(135deg, #1e3a5f, #0d6efd22);
    border: 1px solid #1e3a5f;
    border-radius: 16px;
    padding: 2rem 2.5rem;
    margin-bottom: 2rem;
}

.header-box h1 {
    color: #ffffff;
    font-size: 2rem;
    font-weight: 700;
    margin: 0 0 0.4rem 0;
}

.header-box p {
    color: #a0b4c8;
    font-size: 1rem;
    margin: 0;
}

.result-card {
    border-radius: 12px;
    padding: 1.5rem;
    margin-bottom: 1.2rem;
}

.card-summary {
    background: #e8f4fd;
    border-left: 4px solid #0d6efd;
}

.card-contrib {
    background: #e8f8e8;
    border-left: 4px solid #198754;
}

.card-limits {
    background: #fff3e0;
    border-left: 4px solid #fd7e14;
}

.card-title {
    font-size: 1rem;
    font-weight: 700;
    margin-bottom: 0.7rem;
}

.card-summary .card-title  { color: #0d6efd; }
.card-contrib .card-title  { color: #198754; }
.card-limits  .card-title  { color: #fd7e14; }

.card-body { color: #333; font-size: 0.93rem; line-height: 1.7; }
.card-body ul { padding-left: 1.2rem; margin: 0; }
.card-body li { margin-bottom: 0.4rem; }

.stButton > button {
    background: #0d6efd;
    color: white;
    font-weight: 600;
    border: none;
    border-radius: 8px;
    padding: 0.6rem 2rem;
    width: 100%;
    font-size: 1rem;
}

.stButton > button:hover {
    background: #0b5ed7;
    color: white;
}

.empty-state {
    text-align: center;
    padding: 5rem 2rem;
    color: #aaa;
}

.empty-state div:first-child {
    font-size: 4rem;
    margin-bottom: 1rem;
}
</style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="header-box">
    <h1>🔬 Research Paper AI Assistant</h1>
    <p>Upload any research paper PDF and get an instant AI-powered summary, key contributions & limitations.</p>
</div>
""", unsafe_allow_html=True)

# ── Layout ────────────────────────────────────────────────────────────────────
col_left, col_right = st.columns([1, 1.5], gap="large")

# ── Helper Functions ──────────────────────────────────────────────────────────
def extract_text_from_pdf(uploaded_file) -> str:
    pdf_bytes = uploaded_file.read()
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages_text = [page.get_text() for page in doc]
    doc.close()
    full_text = "\n".join(pages_text)
    words = full_text.split()
    if len(words) > 12000:
        full_text = " ".join(words[:12000]) + "\n\n[... truncated ...]"
    return full_text

def analyze_paper(text: str, api_key: str) -> dict:
    client = anthropic.Anthropic(api_key=api_key)
    prompt = f"""You are an expert academic research analyst. Analyze the following research paper and return a JSON object with exactly these three keys:

1. "summary": A clear, concise summary in 3-5 sentences covering the problem, approach, and results.
2. "key_contributions": A list of 3-6 bullet points of the paper's main contributions.
3. "limitations": A list of 3-5 bullet points of the paper's limitations or future work.

Return ONLY valid JSON — no markdown fences, no extra text.

PAPER TEXT:
{text}"""

    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}]
    )
    raw = message.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw.strip())

# ── Left Column: Inputs ───────────────────────────────────────────────────────
with col_left:
    st.markdown("#### 🔑 API Key")
    api_key = st.text_input(
        "Anthropic API Key",
        type="password",
        placeholder="sk-ant-...",
        label_visibility="collapsed"
    )
    st.caption("Get a free key at [console.anthropic.com](https://console.anthropic.com)")

    st.markdown("#### 📄 Upload Paper")
    uploaded_file = st.file_uploader(
        "Upload Research Paper (PDF)",
        type=["pdf"],
        label_visibility="collapsed"
    )

    if uploaded_file:
        st.success(f"✅ **{uploaded_file.name}**  \n{uploaded_file.size // 1024} KB loaded")

    st.markdown("---")
    analyze_btn = st.button(
        "🔬 Analyze Paper",
        disabled=(not uploaded_file or not api_key)
    )

    if not api_key:
        st.info("👆 Enter your API key to get started.")
    elif not uploaded_file:
        st.info("👆 Upload a PDF to continue.")

# ── Right Column: Results ─────────────────────────────────────────────────────
with col_right:
    if "result" not in st.session_state:
        st.session_state.result = None
    if "error" not in st.session_state:
        st.session_state.error = None

    if analyze_btn:
        st.session_state.result = None
        st.session_state.error = None
        with st.spinner("📖 Reading PDF and analyzing with Claude AI..."):
            try:
                text = extract_text_from_pdf(uploaded_file)
                if len(text.strip()) < 100:
                    st.session_state.error = "⚠️ Could not extract text. This PDF may be a scanned image."
                else:
                    st.session_state.result = analyze_paper(text, api_key)
            except anthropic.AuthenticationError:
                st.session_state.error = "❌ Invalid API key. Please check and try again."
            except json.JSONDecodeError:
                st.session_state.error = "❌ Unexpected output from Claude. Please try again."
            except Exception as e:
                st.session_state.error = f"❌ Error: {str(e)}"

    if st.session_state.error:
        st.error(st.session_state.error)

    elif st.session_state.result:
        r = st.session_state.result

        # Summary
        summary = r.get("summary", "N/A")
        st.markdown(f"""
        <div class="result-card card-summary">
            <div class="card-title">📝 Summary</div>
            <div class="card-body">{summary}</div>
        </div>
        """, unsafe_allow_html=True)

        # Key Contributions
        contribs = r.get("key_contributions", [])
        contrib_items = "".join(f"<li>{c}</li>" for c in contribs)
        st.markdown(f"""
        <div class="result-card card-contrib">
            <div class="card-title">✅ Key Contributions</div>
            <div class="card-body"><ul>{contrib_items}</ul></div>
        </div>
        """, unsafe_allow_html=True)

        # Limitations
        limits = r.get("limitations", [])
        limit_items = "".join(f"<li>{l}</li>" for l in limits)
        st.markdown(f"""
        <div class="result-card card-limits">
            <div class="card-title">⚠️ Limitations</div>
            <div class="card-body"><ul>{limit_items}</ul></div>
        </div>
        """, unsafe_allow_html=True)

    else:
        st.markdown("""
        <div class="empty-state">
            <div>🔬</div>
            <div style="font-size:1.1rem; font-weight:600; color:#555;">Results will appear here</div>
            <div style="font-size:0.9rem; margin-top:0.5rem;">Enter your API key, upload a PDF,<br>and click Analyze Paper</div>
        </div>
        """, unsafe_allow_html=True)
