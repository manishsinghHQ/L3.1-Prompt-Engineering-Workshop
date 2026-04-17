# ⚗️ Prompt Engineering Workshop

A Streamlit app for experimenting with prompting techniques on reasoning tasks using the **Claude API**.

## Features

| Tab | What you can do |
|-----|----------------|
| 🧪 Experiment | Run a single problem through any prompting technique |
| ⚖️ Compare | Side-by-side comparison across multiple techniques |
| 📚 Techniques Guide | Reference for 6 core prompting strategies |
| 📊 History | Review past runs, metrics, and export results |

## Supported Techniques

- **Zero-Shot** — Baseline, no examples
- **Chain-of-Thought (CoT)** — Step-by-step reasoning elicitation
- **Few-Shot** — Worked examples guide output
- **ReAct** — Thought → Action → Observation cycles
- **Self-Consistency** — Multiple reasoning paths, majority vote
- **Role + Constraint** — Persona + output constraints

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the app
streamlit run app.py
```

Then open http://localhost:8501, enter your **Anthropic API key** in the sidebar, and start experimenting.

## Configuration (sidebar)

| Setting | Description |
|---------|-------------|
| API Key | Your Anthropic key (never stored) |
| Model | claude-opus-4-5 / claude-sonnet-4-5 / claude-haiku-4-5 |
| Max Tokens | Response length limit (128–2048) |
| Temperature | Randomness (0 = deterministic, 1 = creative) |
