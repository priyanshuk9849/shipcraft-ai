# ShipCraft AI · V2.1

**[Live conversational website builder](https://priyanshuk9849.github.io/shipcraft-ai/)** · [Source and documentation](https://github.com/priyanshuk9849/shipcraft-ai)

The hosted GitHub Pages edition is a conversational, deterministic browser compiler and visual preview. It asks questions about business goals, collections and fields, page content, and design before generating the website. It exports runnable full-stack source; it does **not** run Python, AI inference, account registration or persistent database APIs on GitHub Pages. The full local source below supports these features when started on a computer.

## Original offline app builder
A working schema-based no-code application compiler, not a production SaaS. Landing page, persistent SQLite projects, editable fields, revisions, preview, local records, exports. Supported targets: installable PWA (local/offline), Chrome/Edge Manifest V3 unpacked extension, and an Electron desktop **source project**. All records are stored on the device of the exported application; cloud sync, authentication in exported apps, integrations and mobile binaries are not implemented. The preview uses a separate storage namespace.

## Run
Windows: extract and run Start-ShipCraft.cmd. Linux/macOS: python -m venv .venv; source .venv/bin/activate; pip install -r requirements.txt; python start.py. Open http://127.0.0.1:8769. Single operator, bind loopback only, not a shared service. Access guarded by loopback host, session cookie and same-origin mutation checks. No public deployment or multi-tenant account system yet.

## CPU-only AI (optional)
Use Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF Q4_K_M (Apache-2.0), downloaded from https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF/tree/f86cb2c1fa58255f8052cc32aeede1b7482d4361, filename qwen2.5-coder-1.5b-instruct-q4_k_m.gguf, size 1117320768 bytes, SHA256 cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046. Download the appropriate official CPU llama.cpp release: https://github.com/ggml-org/llama.cpp/releases/tag/b13759. Verify artifact checksums. Start with python start.py --model PATH_TO_GGUF --llama-server PATH_TO_LLAMA_SERVER. Both processes bind loopback; a generated authentication key connects them. 4 CPU threads, no GPU layers, 2048 context. AI only proposes constrained app schema JSON, not executable arbitrary code. Invalid output is rejected; the fallback is explicitly template-based. Fine-tuning is not completed; training data requires validated examples and separate evaluation.

## Exports
Save the editor before selecting target. PWA: extract, serve on localhost or HTTPS, install from browser; offline after first cache. Extension: extract, Load unpacked using browser developer tools; no declared host permissions; Store acceptance is not claimed. Desktop: extract, npm install, npm start; Windows installer build on Windows using npm run package:win (unsigned, requires Node, build dependencies, signing separately). A source package is not a compiled binary. CSV formula prevention, JSON backup/import. Test exports before deploying production data.

## Next
Advanced designer, multi-tenant auth + DB isolation, shared backend data, tested platform capability matrix, isolated build workers, signed installers, mobile build, GitHub integrations, policy reviews and deployment. Do not expose local V1 to the internet.

Windows shortcut **Start-ShipCraft-With-AI.cmd** downloads the pinned Q4 model and official CPU runtime (~1.15 GB total), verifies SHA-256, and starts inference. Windows execution not tested here. The local template generator works without downloads. Training examples (27 synthetic seeds, 6 held out) are included as initial data, not a trained model.

## V2 — Full-stack Website Factory

The approved peach-pink builder theme is retained. Click **Build full-stack website**.
Use a starter kit (CRM, store operations, bookings, school or blank) or describe
a custom website. With the verified Qwen CPU runtime enabled, it proposes a
declarative schema; no arbitrary generated code is executed. Without the model
the template planner is explicitly identified. The deterministic compiler generates:
- Responsive branded public landing, light/dark themes, split/center layouts,
  and editable public content pages.
- Private authenticated dashboard, up to six relational collections and
  up to ten fields per collection: text, email, number, date, status, references.
- Genuine FastAPI REST backend and SQLite database; user-scoped CRUD,
  search, relationship integrity, optimistic update checks and persisted sessions.
- Password hashing with unique salt and PBKDF2, hashed expiring session tokens,
  HTTP-only same-site cookies, request origin/host checks, size/rate limits.
- Isolated live preview for every saved revision (requires separate test
  signup; changing revision starts a fresh test DB and does not migrate records).
- Download a full-stack source ZIP (frontend, backend, schema JSON, start.py,
  Windows launcher, requirements, Dockerfile and deployment notes). It does not
  contain preview accounts, database records or the LLM weights. Run independent
  exported website via its Start-Web-App.cmd (local port 8080) or python start.py.

Full-stack backend and offline packages are intentionally separate: original
PWA, extension and Electron exports still use their own local browser records.
This release does not synchronize them to the generated database. Models generate
validated app schemas rather than arbitrary code, complex business logic, payments,
public production SaaS or unlimited website types. User accounts isolate data but
do not implement enterprise team roles, e-mail verification or recovery.
Public hosting, TLS, production monitoring, database migration, and full independent
security testing remain deployment milestones. No model fine-tuning was performed.

## V2.1 — Website theme gallery

In Website Factory, choose from eight editable design presets: Classic,
Aurora, Ocean, Noir, Linen, Forest, Studio and Sunset. Each changes the
actual generated website's palette, typography, surface styles and default
landing arrangement; the signed-in workspace uses the same design. You can
override the accent, light/dark setting and split/centered landing layout.
See live preview before saving. Select **Save design** to create a new
revision, then download the source ZIP. The new revision has a fresh preview
database; previous test data stays in its saved revision. Existing definitions
without a preset default to Classic. No model inference needed for theme
changes. Other offline exports and app generation are unchanged.

## V2.2 — Conversational requirements and security
The online builder no longer uses a starter-kit dropdown. Describe your idea, give the business name, choose or customize database collections, field types and relations, public page copy, and theme through chat. Confirm the reviewed blueprint before generating or exporting. The interview is rule-based in the browser; optional Qwen generation runs in the full local edition. Unsupported integrations are called out rather than simulated. The export enforces strict schema validation, parameterized SQL, account-owned records, hashed sessions, JSON body/size/origin checks and response security headers. Site deployment still needs independent security review; no guarantee of immunity from attack.

When running the local ShipCraft server, open http://127.0.0.1:8769/chat-builder/ for the same chat. After confirmation, Start real local preview persists the validated definition and creates the actual local FastAPI test app. Open the generated app to create an account and use the database. The local model still runs via the optional existing Qwen prompt planner.

## V3 Agent Studio (actual local coding model)

**Not the browser-only schema wizard.** Agent Studio is a separate local-first workspace:
- Plan mode interprets free-form requirements, including Hinglish; refine the plan in chat and explicitly approve the build.
- Qwen generates real HTML, CSS and JavaScript. Build and subsequent changes are stored as versioned source files. The default revision mode can change multiple files; choose an individual file for focused changes.
- Interactive preview runs in a browser sandbox on a separate restricted document; desktop/mobile sizes, direct source editing, revision restore and ZIP export.
- For CRUD data apps, an additional AI-generated validated schema produces an independent authenticated FastAPI/SQLite app. It has real registration, CRUD and isolated accounts. Custom frontend and data workspace are **not automatically wired together**. Arbitrary Python/server commands, external APIs, custom auth, payments, and public hosting are not supported by this release.
- No model fallback is disguised as an AI response: if Qwen is offline or output fails validation, the build stops without replacing the earlier version.

### Run on Windows
Download the repository ZIP, extract it, and double-click `Start-ShipCraft-With-AI.cmd`. It downloads the pinned ~1.1 GB Apache-2.0 Qwen2.5-Coder model and verified CPU llama.cpp runtime on first run. Open http://127.0.0.1:8769/agent-studio/ on the same computer. Python 3.11+ and sufficient RAM/disk are required; 4 threads and 8192 model context are configured. The AI may take minutes; this is a small CPU model, not Lovable's cloud-scale agent. The existing offline/PWA/extension/desktop and schema compiler modes remain available.

**GitHub Pages cannot run the AI or Python backend.** The live browser edition remains an explicitly limited rule-based builder. This local studio is not a hosted multi-tenant SaaS. A production version needs isolated build workers, authenticated tenant routing, API secrets management, stronger models, a deployment queue, external integration review, abuse controls, observability and independent security testing.
