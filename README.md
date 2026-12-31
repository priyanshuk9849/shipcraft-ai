# ShipCraft

**Conversational full-stack application builder**

Turn application requirements into an editable plan, preview and exportable source project.

[Try the browser builder](https://priyanshuk9849.github.io/shipcraft-ai/)

## Capabilities

- Guided conversational intake for business goals, collections, fields and branding.
- Deterministic website and application compiler with eight editable themes.
- Local Agent Studio: optional actual CPU Qwen generation of HTML, CSS and JavaScript with revision tracking, preview and export.
- Generated authenticated FastAPI/SQLite CRUD applications from validated data schemas.
- PWA, Manifest V3 browser-extension and Electron desktop source exports.

**Stack:** Python · FastAPI · SQLite · JavaScript · Qwen/llama.cpp

## Run the local workspace

Windows: extract the source and run `Start-ShipCraft.cmd`, or `Start-ShipCraft-With-AI.cmd` for the optional pinned local Qwen model.

Linux/macOS:

```bash
python -m venv .venv
# Activate the virtual environment.
pip install -r requirements.txt
python start.py
```

Open http://127.0.0.1:8769. Agent Studio is available at `/agent-studio/`; the conversational schema builder is at `/chat-builder/`.

[Model setup, execution notes and export instructions](https://github.com/priyanshuk9849/shipcraft-ai/blob/f434bad9fd8522950fab88d16485bd3534257b0b/README.md)

The public GitHub Pages app is a deterministic browser compiler, not hosted AI inference or a Python backend. Generated full-stack CRUD apps run locally. Custom frontend and data workspace are not automatically wired together. No production multi-tenant hosting, arbitrary server execution, paid integration or signed native installer is provided.
