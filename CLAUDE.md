# PdfEditor – Project Guide

<!-- studio-rules:start stack=web (generated from STUDIO_RULES.md in the studio workspace by scripts/sync-studio-rules.ps1; edit there, not here) -->
## Studio rules
These rules are the current best version, not final. When a rule gets in the way or a better practice appears, propose the change. When rules collide, the order is: safety, secrets and the law → the owner's current instruction → the project's CLAUDE.md (an exception there names its reason) → these rules. Older documents cite the previous numbering "studio rule 1–23": 1→A1, 2→G2/F2/W1, 3→A2, 4→A4, 5→A5/A6, 6→G1, 7→A7, 8→A8, 9→A11, 10→A4/A12/G1, 11→G5/F3, 12→A5/A12, 13→A12, 14→G6, 15→G3, 16→G4, 17→G5, 18–19→A5, 20→A8, 21→A9, 22→A10, 23→A3/A8.

- **A1 Language.** Talk to the owner in Czech. Code, identifiers, commit messages, branch names and technical docs are in English. Text that already exists in Czech (Judikatura's docs, the owner's planning notes) stays Czech; translate only what you touch, and ask before a mass translation.
- **A2 Decide or ask.** Decide yourself what is detailed and easy to undo (naming, layout, refactoring, test structure), log it as `delegated` (A8) and say so. Ask first about what is hard to undo, costs money, changes scope, or changes what players or users see in a fundamental way. Every question comes with a recommendation and its trade-off.
- **A3 The owner's answers are input, not law.** The owner often answers quickly and with incomplete information. Follow the answer but log it as `provisional`; when facts, data or later work point elsewhere, say so and recommend the better option instead of holding on to the old answer.
- **A4 Verify before "done".** Run the project's whole suite (`scripts/test.ps1` on this PC, `scripts/test.sh` in the cloud) before saying done or pushing, and give the result. Say plainly what failed or was not run. CI on GitHub runs only by hand; ask before starting it.
- **A5 Git.** Start with `git status`, then `git pull` where the repository has a remote; on local changes or a conflict stop and ask. Repositories on GitHub: short-lived `claude/...` branch, pull request, the owner merges; never push to `main` without asking. Local-only repositories: committing to the main branch is fine. Never force-push or rewrite history. End every task with the sync state: committed or not, pushed or not, which branch.
- **A6 Secrets, builds and private data.** Never commit keys, passwords, keystores, webhooks or tokens, and never commit builds (`.exe`, `.pck`, `.msi`, `.apk`, `.aab`, `.idsig`, build folders); builds are made locally or as CI artifacts. Bookkeeping and personal data never leave this PC. The owner's name and e-mail never go into requests to outside services.
- **A7 Live services and money.** Without the owner's go-ahead: no deploy to production, no store submission, no paid API batch, no message or post sent in the owner's name. A paid model call states its price limit first. A store submission follows `RELEASE_CHECKLIST.md`.
- **A8 Knowledge in its place.** CLAUDE.md holds only rules, commands, structure, invariants ("if you change X, also change Y") and a document map ("read `docs/X.md` before touching Y"); aim for about 200 lines and 16 KB (`scripts/check-claude-md.*` warns, never fails). After every task store what was learned: the owner's corrections → Claude's memory; decisions → `docs/DECISIONS.md` (id, date, source, status `firm` / `provisional` / `delegated` / `finding`; a replaced entry stays, marked "SUPERSEDED (date, by id)"; open questions in their own section); details → a `docs/` file plus one line in the map. Rewrite old text instead of adding next to it. Never infer the state from memory or code when a document states it; numbers that can be generated come from a generator or a `--check` test. End every answer by naming the documents you changed.
- **A9 One visual style per project.** `docs/STYLE_GUIDE.md` holds colours, typography, spacing and shapes, icons and illustration, motion, tone of voice, approved outputs (date, what, why it works) and rejected ones (what went wrong, why). It is learned only from outputs the owner approved. Every new screen, asset, store graphic or post follows it; the direction changes only when the owner says so, logged in `docs/DECISIONS.md`.
- **A10 Code health.** The owner does not read the code. Whoever works in an area checks that its tests would fail if the feature broke, and finds dead code, duplicated logic and needless slowness. Fix them in the same branch when nothing users see changes and the suite passes; anything larger goes to `docs/TECH_DEBT.md` and to the owner. Say in plain words what was improved.
- **A11 Accessibility.** Never rely on colour alone; touch targets at least 48 dp / 44 pt; text scales with the system font size; no flashing above 3 Hz.
- **A12 Repository basics.** Every repository has `README.md`, `LICENSE`, `CHANGELOG.md`, `.editorconfig`, `scripts/test.ps1` + `scripts/test.sh` (the whole suite, one command, including `scripts/check-style.*`: formatter and linter with pinned versions, failing the suite; `scripts/format.*` fixes formatting), `tests/` and `docs/` with `docs/README.md` as the index (English UPPER_SNAKE names; reports in `docs/reports/`, old drafts in `docs/archive/`). A project that will be released also has `RELEASE_CHECKLIST.md`, `PRIVACY.md`, `THIRD_PARTY_NOTICES.md` and `STORE_LISTING.md`. `main` is always releasable; a release is a tag `vX.Y.Z` on `main` with the same version in the project file and `CHANGELOG.md`.
- **A13 Subagents and an advisor.** No permission needed: use subagents wherever they save context or time — broad searches across many files, independent pieces of work in parallel (one per repository or module), long test or log output, and reviews that should not be anchored on the author's view. Do small things (a handful of tool calls) yourself. Brief a subagent fully (goal, files, what done looks like, constraints such as file ownership; parallel agents get their own branch, working folder and temp file names) and check its result before reporting it: a subagent's report is not proof. Pick the model by the work: a cheaper one for read-only searching, the strongest available one for hard design, architecture or review. For a hard or risky decision, consult the strongest model as an advisor (a subagent with a stronger model, or the advisor tool where the client offers it), also without asking. Keep parallel agents to what the task needs (usually fewer than ten).

### Stack rules: web
- **W1 Own rules.** Language support, stack and hosting are set in the project's CLAUDE.md (for example Czech-only, no JavaScript, local-only); user-visible text follows rule G2 unless that file names an exception and its reason.
- **W2 Running services.** A project with a live service names in its CLAUDE.md where it runs, how it is deployed and how to roll back; A7 applies to every deploy.
<!-- studio-rules:end -->

`PdfEditor` is an open-source (MIT) standalone Windows 10/11 desktop PDF editor, PDF downsizer, and silent file-to-PDF converter built by Random Idea Studio.

This repository is an application (not a Godot game): it follows the Python + PySide6 desktop stack below instead of the Godot rules; the studio rules above apply.

## Stack & Licenses (Permissive / LGPL-only, no AGPL)
- **Python 3.12**
- **PySide6 (Qt 6)** – LGPL-3.0 (dynamically linked Qt binaries)
- **pypdfium2** (Google PDFium) – Apache-2.0 / BSD-3-Clause (page rendering)
- **pypdf** – BSD-3-Clause (PDF manipulation & compression)
- **Pillow** – MIT-CMU (image processing, redaction baking, image-to-PDF)
- **pywin32** – PSF-2.0 (silent MS Office COM conversion)

## Architecture
- `src/pdf_editor/core/` – Pure domain & PDF logic (strictly zero `PySide6` imports):
  - `i18n.py` – Multilingual localization (`locales/en.json`, `locales/cs.json`), persisted user preference, system-locale fallback
  - `models.py` – Typed data models (`RectF`, `PointF`, annotations, crop, undo/redo command stack)
  - `presets.py` – PDF downsizing presets (referencing i18n keys)
  - `document.py` – PDF rendering (`pypdfium2`), non-destructive vector/overlay save, and **true irreversible redaction** (high-DPI raster bake that physically destroys underlying text/vectors/pixels)
  - `compressor.py` – PDF downsizing engine
  - `converter.py` – Silent background conversion to PDF (images, text, HTML, Office COM / LibreOffice fallback)
  - `registry.py` – Windows 10/11 `HKCU` context menu registration & uninstallation (no admin rights)
- `src/pdf_editor/ui/` – `PySide6` GUI layer (main editor window, interactive PDF canvas, setup dialog, progress toast, about dialog)
- `locales/` – Translation JSON files (`en.json`, `cs.json`). **Zero user-visible strings in Python code.**

## Naming
- The player-facing name is **PDF Editor** (locales, About, Installed apps, `ProductName` in `assets/version_info.txt`, website). The repository, executable, install folder `%LOCALAPPDATA%\PdfEditor`, registry keys and `APP_NAME` stay `PdfEditor`.

## Key Commands
- Run all tests: `.\scripts\test.ps1` (Linux/cloud: `scripts/test.sh`; includes the style check and the CLAUDE.md size warning)
- Check style: `.\scripts\check-style.ps1` (ruff 0.17.6, config in `ruff.toml`; disabled rules are listed in `docs/TECH_DEBT.md`)
- Fix formatting: `.\scripts\format.ps1`
- Build single distributable installer: `.\scripts\build.ps1` (reads `VERSION` from `src/pdf_editor/__init__.py`, fails if `assets/version_info.txt` differs; outputs `dist\PdfEditor_Setup_v<version>.exe` and `.sha256`, never committed to git)
- Run app in dev mode: `python run_app.py`

## Releases and code signing
- Version lives in `src/pdf_editor/__init__.py` (`VERSION`) and `assets/version_info.txt` (file/product version `X.Y.Z.0`); bump both plus `CHANGELOG.md`, follow `RELEASE_CHECKLIST.md`, tag `vX.Y.Z` on `main`.
- Binaries are published only as GitHub Release assets (website links to `releases/latest`), never committed.
- v1.0.0 was released unsigned and built locally (user decision, 24 Nov 2026), because SignPath Foundation only accepts already released projects.
- Signed releases: run CI by hand with `build_exe` and `sign`; it needs the repository secret `SIGNPATH_API_TOKEN` and the variables `SIGNPATH_ORGANIZATION_ID`, `SIGNPATH_PROJECT_SLUG`, `SIGNPATH_SIGNING_POLICY_SLUG`. The code signing policy text in `README.md` and `SECURITY.md` is required by SignPath Foundation; keep it.

## Project rules
1. Languages (W1): English and Czech. Never hardcode user-visible strings in code — always use `i18n.t("key")` and keep `locales/en.json` and `locales/cs.json` in 100% key parity (verified by `tests/test_i18n.py`).
2. Build output stays out of git (A6): `dist/`, `build/`, `*.exe`.
