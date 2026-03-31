import streamlit as st
import fitz  # PyMuPDF
import anthropic
import json

# ── Page Config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Research Paper AI Assistant",
    page_icon="🔬",
    layout="wide",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=DM+Sans:wght@300;400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.main { background-color: #0f1117; }

h1, h2, h3 { font-family: 'Playfair Display', serif; }

.hero-title {
    font-family: 'Playfair Display', serif;
    font-size: 2.8rem;
    font-weight: 700;
    color: #f0ece2;
    line-height: 1.2;
    margin-bottom: 0.3rem;
}

.hero-sub {
    color: #9a9a8a;
    font-size: 1.05rem;
    font-weight: 300;
    margin-bottom: 2rem;
}

.card {
    background: #1a1d27;
    border: 1px solid #2a2d3a;
    border-radius: 14px;
    padding: 1.6rem 1.8rem;
    margin-bottom: 1.2rem;
}

.card-title {
    font-family: 'Playfair Display', serif;
    font-size: 1.15rem;
    font-weight: 600;
    margin-bottom: 0.8rem;
}

.card-summary .card-title  { color: #7ec8e3; }
.card-contrib .card-title  { color: #a8d8a8; }
.card-limits  .card-title  { color: #f4a261; }

.card p, .card li { color: #c8c8b8; font-size: 0.95rem; line-height: 1.75; }
.card ul { padding-left: 1.2rem; }

.badge {
    display: inline-block;
    font-size: 0.75rem;
    font-weight: 500;
    padding: 3px 10px;
    border-radius: 20px;
    margin-bottom: 0.9rem;
}
.badge-blue   { background: #1a3a4a; color: #7ec8e3; }
.badge-green  { background: #1a3a1a; color: #a8d8a8; }
.badge-orange { background: #3a2a10; color: #f4a261; }

.info-box {
    background: #1e2030;
    border-left: 3px solid #7ec8e3;
    border-radius: 6px;
    padding: 0.8rem 1rem;
    color: #9a9a8a;
    font-size: 0.88rem;
    margin-bottom: 1.5rem;
}

.stButton > button {
    background: linear-gradient(135deg, #7ec8e3, #5aa0c0);
    color: #0f1117;
    font-weight: 600;
    border: none;
    border-radius: 8px;
    padding: 0.6rem 2rem;
    font-size: 0.95rem;
    width: 100%;
    transition: opacity 0.2s;
}
.stButton > button:hover { opacity: 0.85; }

.stFileUploader {
    border: 1.5px dashed #2a2d3a !important;
    border-radius: 10px !important;
}

footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ── Helper: Extract text from PDF ────────────────────────────────────────────
def extract_text_from_pdf(uploaded_file) -> str:
    pdf_bytes = uploaded_file.read()
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages_text = []
    for page in doc:
        pages_text.append(page.get_text())
    doc.close()
    full_text = "\n".join(pages_text)
    # Limit to ~12,000 words to stay within token limits
    words = full_text.split()
    if len(words) > 12000:
        full_text = " ".join(words[:12000]) + "\n\n[... truncated for length ...]"
    return full_text


# ── Helper: Call Claude API ───────────────────────────────────────────────────
def analyze_paper(text: str, api_key: str) -> dict:
    client = anthropic.Anthropic(api_key=api_key)

    prompt = f"""You are an expert academic research analyst. Analyze the following research paper and return a JSON object with exactly these three keys:

1. "summary": A clear, concise summary of the paper in 3–5 sentences. Cover the problem, approach, and main results.
2. "key_contributions": A list of 3–6 bullet points describing the paper's main contributions to the field.
3. "limitations": A list of 3–5 bullet points describing the limitations, weaknesses, or future work mentioned or implied in the paper.

Return ONLY valid JSON — no markdown fences, no preamble.

PAPER TEXT:
{text}
"""

    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}]
    )

    raw = message.content[0].text.strip()
    # Strip markdown fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw.strip())


# ── UI Layout ─────────────────────────────────────────────────────────────────
col_left, col_right = st.columns([1, 1.6], gap="large")

with col_left:
    st.markdown('<div class="hero-title">Research Paper<br>AI Assistant</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-sub">Upload any research paper PDF and get an instant<br>AI-powered summary, contributions & limitations.</div>', unsafe_allow_html=True)

    st.markdown('<div class="info-box">🔑 Requires an <b>Anthropic API key</b>. Get one free at <a href="https://console.anthropic.com" target="_blank" style="color:#7ec8e3">console.anthropic.com</a></div>', unsafe_allow_html=True)

    api_key = st.text_input(
        "Anthropic API Key",
        type="password",
        placeholder="sk-ant-...",
        help="Your key is never stored — it's used only for this session."
    )

    uploaded_file = st.file_uploader(
        "Upload Research Paper (PDF)",
        type=["pdf"],
        help="Works best with text-based PDFs (not scanned images)."
    )

    analyze_btn = st.button("🔬 Analyze Paper", disabled=(not uploaded_file or not api_key))

    if uploaded_file:
        st.success(f"📄 **{uploaded_file.name}** loaded ({uploaded_file.size // 1024} KB)")


with col_right:
    if "result" not in st.session_state:
        st.session_state.result = None
    if "error" not in st.session_state:
        st.session_state.error = None

    if analyze_btn:
        st.session_state.result = None
        st.session_state.error = None
        with st.spinner("Reading PDF and analyzing with Claude…"):
            try:
                text = extract_text_from_pdf(uploaded_file)
                if len(text.strip()) < 100:
                    st.session_state.error = "Could not extract text from this PDF. It may be a scanned image. Try a text-based PDF."
                else:
                    result = analyze_paper(text, api_key)
                    st.session_state.result = result
            except anthropic.AuthenticationError:
                st.session_state.error = "Invalid API key. Please check and try again."
            except json.JSONDecodeError:
                st.session_state.error = "Claude returned unexpected output. Try again."
            except Exception as e:
                st.session_state.error = f"Error: {str(e)}"

    if st.session_state.error:
        st.error(st.session_state.error)

    if st.session_state.result:
        r = st.session_state.result

        # Summary
        st.markdown(f"""
        <div class="card card-summary">
            <div class="badge badge-blue">📝 Summary</div>
            <p>{r.get("summary", "N/A")}</p>
        </div>
        """, unsafe_allow_html=True)

        # Key Contributions
        contribs = r.get("key_contributions", [])
        contrib_html = "".join(f"<li>{c}</li>" for c in contribs)
        st.markdown(f"""
        <div class="card card-contrib">
            <div class="badge badge-green">✅ Key Contributions</div>
            <ul>{contrib_html}</ul>
        </div>
        """, unsafe_allow_html=True)

        # Limitations
        limits = r.get("limitations", [])
        limits_html = "".join(f"<li>{l}</li>" for l in limits)
        st.markdown(f"""
        <div class="card card-limits">
            <div class="badge badge-orange">⚠️ Limitations</div>
            <ul>{limits_html}</ul>
        </div>
        """, unsafe_allow_html=True)

    elif not analyze_btn:
        st.markdown("""
        <div style="text-align:center; padding: 4rem 2rem; color: #3a3d4a;">
            <div style="font-size:3.5rem; margin-bottom:1rem;">🔬</div>
            <div style="font-family:'Playfair Display',serif; font-size:1.2rem; color:#4a4d5a;">
                Upload a PDF and click Analyze<br>to see results here
            </div>
        </div>
        """, unsafe_allow_html=True)
