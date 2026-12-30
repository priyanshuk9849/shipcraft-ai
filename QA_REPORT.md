# ShipCraft AI V1 verification (2026-12-30)
## Verified on Linux x64 CPU (9.7 GiB RAM environment)
- 6 compiler unit tests passed: templates, invalid/duplicate fields, target archive structure, injection as inert configuration, unsupported target rejection.
- HTTP and actual headless Chromium workflow passed: unauthorized API blocked, origin enforcement, validation, revision conflict/restore, editor add field and save, preview create/edit, three real ZIP downloads, 390px responsive layout with no overflow/JS page errors. Actual exported PWA record persisted and reloaded offline under active service worker.
- Electron 45.8.3 desktop source package executed in Linux headless Electron test; add record/reload persisted. Windows installer not built or signed or tested.
- MV3 extension ZIP actually loaded in Electron Chromium extension compatibility harness; generated page served at chrome-extension:// and add/reload passed. Native Chrome/Edge developer-mode installation not tested. No host permissions; Store review not tested.
- Actual Qwen2.5-Coder 1.5B GGUF Q4_K_M (SHA256 verified), llama.cpp b13759 CPU only (4 threads, zero GPU layers). HTTP schema generation: reading log 10.49s; inventory 9.26s. Actual browser prompt-to-schema and preview record test also passed. Tested simple schema apps only. No AI model training performed.
- The first full Chromium download returned 403; local Chromium headless test dependency was installed from npm and actual desktop/extension harness used Electron. Full Chromium extension UI unavailable in the headless shell. Initial extension harness click was outside headless viewport; fixed by setting viewport and submitting form keyboard; repeat test passed.
- Fine-tuning: 27 synthetic seed examples + 6 distinct holdouts created and validated. No tuning or accuracy improvement claim. A quality corpus and controlled CPU training benchmark remain needed.
- Windows starter and checksum bootstrap statically checked, not run on physical Windows. Models and runtimes download on first use, not included in source. Source exports are local-only; no synced backend for generated apps.
- NOT a production multi-tenant SaaS: account/auth, deployment, hosted data sync, full drag-drop designer, arbitrary integrations, signed binaries, mobile native APK and real Chrome Store testing remain future phases.

## V1.1 peach-cloud redesign
New peach/pink gradient landing, black typography, animated glass platform cards, light studio chrome. Generated app runtime colors remain independent. Re-ran all six unit tests and browser/API workflow including saved project preview, three ZIPs, mobile width and PWA offline reload; passed. Full Chrome/Edge installation remains unverified; prior Electron MV3 runtime result is unchanged. No backend or model changes.

# V2 full-stack release — 30 December 2026

Verified on Linux x86-64, actual local Chromium browser and FastAPI servers.
The approved peach-pink ShipCraft theme remains intact. Full-stack exports
are independent from offline PWA/extension/desktop exports.

- 53 actual integration/browser checks passed: protected builder, signup/login/
  logout, salted password hash, request origin/host/size checks, session cookie
  flags, record CRUD, stale revisions, relationship integrity, cross-account
  read/update/delete/reference rejection, per-revision preview isolation, exact
  source ZIP, fresh standalone database, restart persistence, public page and
  layouts, dark theme, actual booking through browser, mobile builder width.
- 7 full-stack compiler/schema tests passed; 6 original engine tests passed.
- V1 browser regression passed, including actual offline PWA reload and all
  three previous export downloads. Native Chrome extension install not retested.
- Actual pinned Qwen2.5-Coder 1.5B-Instruct Q4_K_M (CPU; no fine-tuning):
  Library Management with Books, Loans + reference, author, due date and
  About page: HTTP 200 in 19.87s on the test computer.
  Repair Workshop with Customers, Repairs + reference, cost, status and
  dark theme: HTTP 200 in 16.48s. Initially the model emitted shorthand #333
  and a text field with choices. The compiler now safely normalizes shorthand
  and declared enumerations; strict validation remains. Very different prompts
  can still fail validation rather than emit unsafe code.
- Both model-planned sample source ZIPs were extracted and started independently.
  Real signup, related data creation and database-derived counts passed.
- Exported ClientFlow Pro was separately launched and restarted, verifying data
  and authenticated session persistence; browser signup and record CRUD passed.
- No public deployment, native Windows execution, payment integration, production
  pentest or arbitrary-code generation is claimed. Generated business workspaces
  are schema-driven, with separate personal accounts, not shared enterprise RBAC.
  Exported source does not include test records, default login credentials,
  model weights, or private account data. Windows launcher and Dockerfile provided
  but not physically tested on Windows or deployed in Docker here.

Recorded verification logs are included in QA/ (synthetic test data only).

## V2.1 — Theme gallery
- 27 new actual browser/schema checks: eight distinct visual treatments,
  instant preview, editable accent, persisted selected theme, safe invalid
  preset rejection, backward-compatible default, export and independent
  signup/record creation, mobile layouts, no JavaScript page errors.
- Existing 53 integration/browser checks, 7 schema tests and 6 original
  compiler unit tests passed. AI model unchanged; prior CPU-generation
  log is historical, not re-run for this visual update.
- Local Linux browser verification; Windows device and public internet
  deployment not tested. Theme changes are not arbitrary page/code generation.

## V2.2 — Conversation-first browser compiler
- 17 conversation/validation checks and 18 independently launched backend/security checks passed, including custom clinic records, relationships, page copy and Noir theme; actual SQLite data survived restart, unauthorized/cross-account requests denied, SQL-shaped input inert.
- Additional local builder API checks: unauthenticated import denied; chat entry and assets served; validated conversational schema imported into the protected workspace; actual preview signup, SQLite and invalid preset rejection passed.
- Online rule-based interview, not hosted Qwen. The generated app's backend is real and runs locally. No comprehensive security audit or guarantee of immunity from attack. Production prerequisites in SECURITY.md.
