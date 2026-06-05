# SQL Agent

Lightweight SQL agent that builds SQL queries and executes them against a local
SQLite database (Chinook sample DB).

Quick start

1. Create a virtualenv and install requirements:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Create a `.env` file from `.env.example` and set any required values.

3. Run the application (top-level launcher):

```bash
python3 main.py
```

Project layout

- `src/agents/` — agent implementation (prompts, tools, graph)
- `src/main.py` — entrypoint for running the agent
- `data/Chinook.db` — local SQLite sample DB
- `archive/` — older files (e.g. archived `v1.py`)
