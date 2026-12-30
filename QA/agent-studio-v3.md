# Agent Studio V3 — measured local verification (2026-12-30)

Model: Qwen2.5-Coder-1.5B-Instruct Q4_K_M, pinned and SHA-256 verified by setup_cpu.py; llama.cpp b13759 CPU only, 4 threads, 8192 context. No fine-tuning, cloud model or fabricated responses.

- Actual English coffee shop plan: HTTP 200, 9.3 s. First attempt returned malformed lists; added schema/example and normalization.
- Initial generation attempts returned a wrong JSON file layout; added structured response schema. Actual source build then returned HTTP 200 in 62.4 s (HTML/CSS/JS).
- First source had empty JavaScript; the initial style revision changed CSS to requested cream and forest green in 23.8 s. Added an explicit missing-event-binding guard and a targeted JavaScript generation step.
- Actual targeted JS revisions were made by the model. Initial JS edit returned a nonfunctional string, then raw-code generation produced a real click handler. The browser exposed incorrect category behavior and the missing all-items reset. After explicit debugging feedback, the model corrected the condition in a 28.9 s edit.
- Final native Chromium 131 browser test: Espresso only, Latte only, Tea only, All three after fourth click; no page errors. Mobile-width preview 390 px, Code view, revision history, and source-check panel displayed. Export ZIP passed CRC and contained custom frontend source. The actual final source is published as docs/examples/bean-and-bloom.html.
- This is a human-guided iterative coding workflow, not a demonstrated autonomous general bug fixer. The tiny CPU model's initial layout was basic, not premium. Stronger models may improve outputs at additional machine cost.
- Three integration test cases using **mocked model responses** pass: project plan/build/revise/restore/export with auth/origin/version checks, unsafe input and JS syntax validation, missing-code repair and separate data app ZIP. Classic browser planner: 17 checks pass. No claim the actual AI generated and connected an arbitrary full-stack backend.
- Custom front-end is sandboxed. Separate authenticated FastAPI/SQLite workspace is built from validated schema. No real user records, live payment, external APIs, public model hosting, arbitrary code execution in server, production tenant isolation, or physical Windows hardware were tested.

GitHub Pages is Browser Lite/portfolio only. Agent Studio is real local CPU software; download and run the launcher. Do not deploy its loopback-only API directly to the public internet.
