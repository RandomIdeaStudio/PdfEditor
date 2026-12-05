# Decisions – PdfEditor

Format: studio rule A8. Status: firm / provisional / delegated / finding; a replaced row stays, marked "SUPERSEDED (date, by id)".

| Id | Date | Status | Decision | Reason | Source |
|---|---|---|---|---|---|
| D1 | 2026-12-05 | delegated | Python line length 100 (`ruff.toml`, `.editorconfig`). | Only 20 lines exceed 100, against 139 over 88. | Claude, style-check rollout (studio decision S7) |
| D2 | 2026-12-05 | delegated | ruff rules BLE001, S110, S112 and UP042 disabled. | Catch-all fallbacks are deliberate; changing them or the enum base would change behaviour. Details in `docs/TECH_DEBT.md`. | Claude, style-check rollout |
| D3 | 2026-12-05 | delegated | PdfEditor uses the `web` stack section of the studio rules although it is a desktop app. | The section only says the project's own CLAUDE.md sets its stack and language rules. | Claude (studio decision S6) |

## Open questions
- None.
