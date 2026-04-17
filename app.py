import streamlit as st
import anthropic
import time
import json
from datetime import datetime

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Prompt Engineering Workshop",
    page_icon="⚗️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Sora:wght@300;400;600;700&display=swap');

:root {
    --bg: #0d0f14;
    --surface: #13161e;
    --border: #1e2330;
    --accent: #7c6af7;
    --accent2: #4fd1c5;
    --accent3: #f6ad55;
    --text: #e2e8f0;
    --muted: #718096;
    --success: #48bb78;
    --danger: #fc8181;
}

html, body, [class*="css"] {
    font-family: 'Sora', sans-serif;
    background-color: var(--bg);
    color: var(--text);
}

.stApp { background: var(--bg); }

/* Sidebar */
[data-testid="stSidebar"] {
    background: var(--surface) !important;
    border-right: 1px solid var(--border);
}
[data-testid="stSidebar"] * { color: var(--text) !important; }

/* Headers */
h1, h2, h3 { font-family: 'Sora', sans-serif; font-weight: 700; }

/* Metrics */
[data-testid="stMetric"] {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1rem 1.2rem;
}
[data-testid="stMetricValue"] { color: var(--accent) !important; font-family: 'JetBrains Mono', monospace; }
[data-testid="stMetricLabel"] { color: var(--muted) !important; font-size: 0.75rem; }

/* Text areas */
textarea {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    color: var(--text) !important;
    font-family: 'JetBrains Mono', monospace !important;
    border-radius: 8px !important;
    font-size: 0.85rem !important;
}
textarea:focus { border-color: var(--accent) !important; box-shadow: 0 0 0 2px rgba(124,106,247,0.2) !important; }

/* Select boxes & inputs */
.stSelectbox > div > div, .stTextInput > div > div {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    color: var(--text) !important;
}

/* Buttons */
.stButton > button {
    background: var(--accent) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-family: 'Sora', sans-serif !important;
    font-weight: 600 !important;
    padding: 0.5rem 1.5rem !important;
    transition: all 0.2s !important;
}
.stButton > button:hover { opacity: 0.85 !important; transform: translateY(-1px); box-shadow: 0 4px 16px rgba(124,106,247,0.4) !important; }

/* Expander */
.streamlit-expanderHeader {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    color: var(--text) !important;
    font-weight: 600 !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] { background: var(--surface); border-radius: 12px; padding: 4px; border: 1px solid var(--border); }
.stTabs [data-baseweb="tab"] { color: var(--muted) !important; border-radius: 8px !important; font-weight: 600; }
.stTabs [aria-selected="true"] { background: var(--accent) !important; color: white !important; }

/* Code blocks */
code { font-family: 'JetBrains Mono', monospace !important; }
pre { background: var(--surface) !important; border: 1px solid var(--border) !important; border-radius: 8px !important; }

/* Custom cards */
.card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.2rem 1.5rem;
    margin: 0.5rem 0;
}
.card-accent { border-left: 3px solid var(--accent); }
.card-success { border-left: 3px solid var(--success); }
.card-warn    { border-left: 3px solid var(--accent3); }

.badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 999px;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
}
.badge-purple { background: rgba(124,106,247,0.2); color: var(--accent); }
.badge-teal   { background: rgba(79,209,197,0.2);  color: var(--accent2); }
.badge-orange { background: rgba(246,173,85,0.2);  color: var(--accent3); }

.divider { border: none; border-top: 1px solid var(--border); margin: 1.5rem 0; }

.mono { font-family: 'JetBrains Mono', monospace; font-size: 0.85rem; }
</style>
""", unsafe_allow_html=True)

# ── Session State ─────────────────────────────────────────────────────────────
if "history" not in st.session_state:
    st.session_state.history = []
if "api_key" not in st.session_state:
    st.session_state.api_key = ""

# ── Prompt Templates ──────────────────────────────────────────────────────────
TEMPLATES = {
    "Zero-Shot": {
        "system": "You are a helpful assistant.",
        "user": "Solve the following problem step by step:\n\n{problem}",
        "description": "No examples — model relies purely on pre-trained knowledge.",
        "badge": "badge-teal",
    },
    "Chain-of-Thought (CoT)": {
        "system": "You are a careful, logical reasoning assistant. Always think step by step before giving your final answer.",
        "user": "Let's think step by step.\n\nProblem: {problem}\n\nReasoning:",
        "description": "Elicits intermediate reasoning steps before the final answer.",
        "badge": "badge-purple",
    },
    "Few-Shot": {
        "system": "You are a helpful assistant. Follow the examples below.",
        "user": """Here are some examples:

Example 1:
Input: What is 15% of 200?
Output: 15% of 200 = 0.15 × 200 = 30

Example 2:
Input: If a train travels 60 mph for 2.5 hours, how far does it go?
Output: Distance = speed × time = 60 × 2.5 = 150 miles

Now solve:
Input: {problem}
Output:""",
        "description": "Provides worked examples to guide output format and reasoning.",
        "badge": "badge-orange",
    },
    "ReAct (Reason + Act)": {
        "system": "You are an agent that reasons before acting. For every step, write Thought → Action → Observation.",
        "user": """Use the ReAct framework to solve this problem.

Format:
Thought: [your reasoning]
Action: [what you would do / compute]
Observation: [result of the action]
... (repeat as needed)
Final Answer: [your conclusion]

Problem: {problem}""",
        "description": "Interleaves reasoning traces with simulated actions (ReAct pattern).",
        "badge": "badge-purple",
    },
    "Self-Consistency": {
        "system": "You are a reasoning assistant. Generate multiple independent solutions and then identify the most consistent answer.",
        "user": """Solve this problem using 3 independent reasoning paths, then determine the most consistent answer.

Problem: {problem}

Path 1:
Path 2:
Path 3:

Most consistent answer:""",
        "description": "Samples multiple reasoning paths and aggregates via majority vote.",
        "badge": "badge-teal",
    },
    "Role + Constraint": {
        "system": "You are a senior software engineer specializing in algorithm design. Provide concise, precise answers. Avoid unnecessary explanation.",
        "user": "As an expert, solve this with minimal but correct reasoning:\n\n{problem}",
        "description": "Assigns a persona and adds output constraints to shape response quality.",
        "badge": "badge-orange",
    },
}

TASK_EXAMPLES = [
    "A bat and a ball together cost $1.10. The bat costs $1.00 more than the ball. How much does the ball cost?",
    "If all Bloops are Razzies and all Razzies are Lazzies, are all Bloops definitely Lazzies?",
    "A farmer has 17 sheep. All but 9 die. How many sheep are left?",
    "Write a Python function that returns the nth Fibonacci number using dynamic programming.",
    "You have two ropes. Each takes exactly 1 hour to burn (non-uniform). Measure 45 minutes.",
    "What is the sum of all integers from 1 to 100?",
]

MODELS = [
    "claude-opus-4-5",
    "claude-sonnet-4-5",
    "claude-haiku-4-5",
]

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚗️ Workshop Config")
    st.markdown('<hr class="divider">', unsafe_allow_html=True)

    api_key_input = st.text_input(
        "Anthropic API Key",
        type="password",
        placeholder="sk-ant-api03-...",
        help="Paste your Anthropic API key. Used only in this session.",
        key="api_key_widget",
    )
    # Strip whitespace/newlines that can cause 401 errors
    api_key_input = api_key_input.strip()
    if api_key_input:
        st.session_state.api_key = api_key_input

    # Visual confirmation of key status
    if st.session_state.api_key:
        k = st.session_state.api_key
        masked = k[:12] + "..." + k[-4:] if len(k) > 16 else k[:4] + "..."
        st.markdown(f'''<p style="color:#48bb78;font-size:0.75rem;">✅ Key set: <code>{masked}</code></p>''', unsafe_allow_html=True)
    else:
        st.markdown('<p style="color:#fc8181;font-size:0.75rem;">⚠️ Enter your Anthropic API key above</p>', unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("**Model**")
    model = st.selectbox("", MODELS, label_visibility="collapsed")

    st.markdown("**Max Tokens**")
    max_tokens = st.slider("", 128, 2048, 512, 64, label_visibility="collapsed")

    st.markdown("**Temperature**")
    temperature = st.slider("", 0.0, 1.0, 0.3, 0.05, label_visibility="collapsed")

    st.markdown("---")
    st.markdown("**About**")
    st.markdown(
        '<div class="card card-accent" style="font-size:0.8rem; color:#a0aec0;">'
        "Experiment with prompt engineering patterns for reasoning tasks. "
        "Compare techniques side-by-side and build intuition for what works."
        "</div>",
        unsafe_allow_html=True,
    )

    if st.session_state.history:
        st.markdown("---")
        if st.button("🗑 Clear History"):
            st.session_state.history = []
            st.rerun()

# ── Main Layout ───────────────────────────────────────────────────────────────
st.markdown("# ⚗️ Prompt Engineering Workshop")
st.markdown(
    '<p style="color:#718096; margin-top:-0.5rem; margin-bottom:1.5rem;">'
    "Optimizing prompts for reasoning tasks · Claude API"
    "</p>",
    unsafe_allow_html=True,
)

tabs = st.tabs(["🧪 Experiment", "⚖️ Compare", "📚 Techniques Guide", "📊 History"])

# ─── TAB 1 – Experiment ───────────────────────────────────────────────────────
with tabs[0]:
    col_left, col_right = st.columns([1, 1], gap="large")

    with col_left:
        st.markdown("### 🎯 Task")

        example_choice = st.selectbox(
            "Quick-load a reasoning problem",
            ["(choose an example…)"] + TASK_EXAMPLES,
        )
        problem = st.text_area(
            "Your problem / prompt",
            value=example_choice if example_choice != "(choose an example…)" else "",
            height=130,
            placeholder="Enter any reasoning, logic, math, or coding problem…",
        )

        st.markdown("### 🔧 Technique")
        technique = st.selectbox("Prompting strategy", list(TEMPLATES.keys()))
        tmpl = TEMPLATES[technique]

        st.markdown(
            f'<div class="card card-accent" style="font-size:0.82rem;">'
            f'<span class="badge {tmpl["badge"]}">{technique}</span>&nbsp;&nbsp;'
            f'{tmpl["description"]}</div>',
            unsafe_allow_html=True,
        )

        with st.expander("✏️ Edit prompt template"):
            sys_prompt = st.text_area("System prompt", tmpl["system"], height=90, key="sys_edit")
            usr_prompt = st.text_area("User prompt template", tmpl["user"], height=160, key="usr_edit")

        run = st.button("▶ Run Experiment", use_container_width=True)

    with col_right:
        st.markdown("### 📤 Output")

        if run:
            api_key_clean = st.session_state.api_key.strip()
            if not api_key_clean:
                st.error("⚠️ Please enter your Anthropic API key in the sidebar.")
            elif not problem.strip():
                st.warning("Please enter a problem to solve.")
            else:
                filled_user = usr_prompt.replace("{problem}", problem)
                with st.spinner("Calling Claude…"):
                    t0 = time.time()
                    try:
                        client = anthropic.Anthropic(api_key=api_key_clean)
                        resp = client.messages.create(
                            model=model,
                            max_tokens=max_tokens,
                            temperature=temperature,
                            system=sys_prompt,
                            messages=[{"role": "user", "content": filled_user}],
                        )
                        elapsed = time.time() - t0
                        output_text = resp.content[0].text
                        input_tok = resp.usage.input_tokens
                        output_tok = resp.usage.output_tokens

                        # Save to history
                        st.session_state.history.append({
                            "timestamp": datetime.now().strftime("%H:%M:%S"),
                            "technique": technique,
                            "model": model,
                            "problem": problem[:80] + ("…" if len(problem) > 80 else ""),
                            "output": output_text,
                            "input_tokens": input_tok,
                            "output_tokens": output_tok,
                            "latency": round(elapsed, 2),
                            "temperature": temperature,
                        })

                        # Metrics
                        m1, m2, m3 = st.columns(3)
                        m1.metric("Latency", f"{elapsed:.2f}s")
                        m2.metric("Input tokens", input_tok)
                        m3.metric("Output tokens", output_tok)

                        st.markdown('<div class="card card-success" style="margin-top:1rem;">', unsafe_allow_html=True)
                        st.markdown(output_text)
                        st.markdown("</div>", unsafe_allow_html=True)

                        with st.expander("🔍 View full prompt sent"):
                            st.code(f"SYSTEM:\n{sys_prompt}\n\nUSER:\n{filled_user}", language="markdown")

                    except Exception as e:
                        st.error(f"API error: {e}")
        else:
            st.markdown(
                '<div class="card" style="height:320px; display:flex; align-items:center; '
                'justify-content:center; color:#4a5568; font-size:0.9rem;">'
                "Output will appear here after you run an experiment."
                "</div>",
                unsafe_allow_html=True,
            )

# ─── TAB 2 – Compare ──────────────────────────────────────────────────────────
with tabs[1]:
    st.markdown("### ⚖️ Side-by-Side Technique Comparison")
    st.markdown(
        '<p style="color:#718096; font-size:0.85rem;">Run the same problem across multiple techniques and compare results.</p>',
        unsafe_allow_html=True,
    )

    cmp_problem = st.text_area(
        "Problem to compare",
        height=100,
        placeholder="Enter a reasoning problem…",
        key="cmp_problem",
    )

    selected_techniques = st.multiselect(
        "Select techniques to compare (2–4 recommended)",
        list(TEMPLATES.keys()),
        default=["Zero-Shot", "Chain-of-Thought (CoT)", "Few-Shot"],
    )

    run_compare = st.button("▶ Run Comparison", use_container_width=True)

    if run_compare:
        api_key_clean = st.session_state.api_key.strip()
        if not api_key_clean:
            st.error("⚠️ Please enter your Anthropic API key in the sidebar.")
        elif not cmp_problem.strip():
            st.warning("Please enter a problem.")
        elif len(selected_techniques) < 2:
            st.warning("Select at least 2 techniques.")
        else:
            client = anthropic.Anthropic(api_key=api_key_clean)
            cols = st.columns(len(selected_techniques))
            for i, tech in enumerate(selected_techniques):
                tmpl = TEMPLATES[tech]
                filled = tmpl["user"].replace("{problem}", cmp_problem)
                with cols[i]:
                    st.markdown(
                        f'<span class="badge {tmpl["badge"]}">{tech}</span>',
                        unsafe_allow_html=True,
                    )
                    with st.spinner(f"Running {tech}…"):
                        t0 = time.time()
                        try:
                            resp = client.messages.create(
                                model=model,
                                max_tokens=max_tokens,
                                temperature=temperature,
                                system=tmpl["system"],
                                messages=[{"role": "user", "content": filled}],
                            )
                            elapsed = time.time() - t0
                            txt = resp.content[0].text
                            st.metric("Latency", f"{elapsed:.2f}s")
                            st.metric("Tokens out", resp.usage.output_tokens)
                            st.markdown(
                                f'<div class="card" style="height:360px; overflow-y:auto; font-size:0.82rem;">{txt}</div>',
                                unsafe_allow_html=True,
                            )
                        except Exception as e:
                            st.error(str(e))

# ─── TAB 3 – Techniques Guide ─────────────────────────────────────────────────
with tabs[2]:
    st.markdown("### 📚 Prompt Engineering Techniques")

    guide = [
        ("Zero-Shot", "badge-teal", "No examples provided. The model uses only its pre-trained knowledge and the instruction.", "✅ Simple tasks\n✅ Quick prototyping\n❌ Complex multi-step reasoning"),
        ("Chain-of-Thought (CoT)", "badge-purple", "Prefix your prompt with 'Let's think step by step' to elicit intermediate reasoning. Dramatically improves math and logic accuracy.", "✅ Math / logic\n✅ Multi-step problems\n✅ When explanation matters"),
        ("Few-Shot", "badge-orange", "Provide 2–5 worked examples before the actual question. The model infers the pattern and applies it.", "✅ Structured output\n✅ Domain-specific formats\n✅ Classification tasks"),
        ("ReAct", "badge-purple", "Interleave Thought → Action → Observation cycles. Mimics agent-style reasoning and tool use.", "✅ Agent workflows\n✅ Multi-hop retrieval\n✅ Decision-making chains"),
        ("Self-Consistency", "badge-teal", "Sample multiple reasoning paths (temperature > 0) and pick the majority answer. Boosts reliability on ambiguous tasks.", "✅ High-stakes answers\n✅ When a single run might hallucinate\n❌ Latency-sensitive apps"),
        ("Role + Constraint", "badge-orange", "Assign a persona (system prompt) and add output constraints. Shapes tone, depth, and format without examples.", "✅ Expert-level answers\n✅ Specific writing styles\n✅ Format control"),
    ]

    for name, badge, desc, when in guide:
        st.markdown(
            f'<div class="card card-accent" style="margin-bottom:0.8rem;">'
            f'<div style="display:flex; align-items:center; gap:0.75rem; margin-bottom:0.5rem;">'
            f'<span class="badge {badge}">{name}</span>'
            f'</div>'
            f'<p style="margin:0 0 0.5rem; font-size:0.875rem;">{desc}</p>'
            f'<pre style="background:#0d0f14; border:1px solid #1e2330; border-radius:6px; padding:0.6rem; font-size:0.75rem; margin:0; white-space:pre-wrap;">{when}</pre>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.markdown("---")
    st.markdown("### 💡 Golden Rules")
    rules = [
        ("Be specific", "Vague instructions → vague outputs. Spell out format, length, and style."),
        ("Use delimiters", "Separate instructions from content using ```, XML tags, or triple quotes."),
        ("Positive framing", "'Do X' outperforms 'Don't do Y' for most models."),
        ("Temperature tuning", "Use low temp (0.0–0.3) for factual/reasoning; higher for creative tasks."),
        ("Iterate", "Treat prompts as code. Version them, test them, measure them."),
    ]
    for title, body in rules:
        st.markdown(
            f'<div class="card card-warn" style="margin-bottom:0.6rem;">'
            f'<strong>{title}</strong> — <span style="color:#a0aec0; font-size:0.85rem;">{body}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

# ─── TAB 4 – History ─────────────────────────────────────────────────────────
with tabs[3]:
    st.markdown("### 📊 Experiment History")

    if not st.session_state.history:
        st.info("No experiments yet. Run some prompts in the Experiment tab!")
    else:
        # Summary stats
        total = len(st.session_state.history)
        avg_lat = sum(h["latency"] for h in st.session_state.history) / total
        total_tok = sum(h["input_tokens"] + h["output_tokens"] for h in st.session_state.history)

        m1, m2, m3 = st.columns(3)
        m1.metric("Total Runs", total)
        m2.metric("Avg Latency", f"{avg_lat:.2f}s")
        m3.metric("Total Tokens Used", total_tok)

        st.markdown("---")

        for i, h in enumerate(reversed(st.session_state.history)):
            tmpl = TEMPLATES.get(h["technique"], {})
            badge_cls = tmpl.get("badge", "badge-purple")
            with st.expander(f'[{h["timestamp"]}] {h["technique"]} — {h["problem"]}'):
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Latency", f'{h["latency"]}s')
                c2.metric("Input tok", h["input_tokens"])
                c3.metric("Output tok", h["output_tokens"])
                c4.metric("Temp", h["temperature"])
                st.markdown(
                    f'<div class="card" style="font-size:0.82rem; margin-top:0.5rem;">{h["output"]}</div>',
                    unsafe_allow_html=True,
                )

        if st.button("⬇ Export history as JSON"):
            st.download_button(
                "Download JSON",
                data=json.dumps(st.session_state.history, indent=2),
                file_name="prompt_workshop_history.json",
                mime="application/json",
            )
