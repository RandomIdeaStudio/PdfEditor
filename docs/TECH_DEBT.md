# Technical debt

Known code-health issues that were not fixed in place (studio rule A10). Format: date, what, why, how to fix.

## Lint rules disabled in `ruff.toml`

- **2026-12-05 – BLE001 (blind `except Exception`), 37 places.** Why: core and UI code use broad catches
  as deliberate fallbacks (font loading, Office/LibreOffice/browser conversion, registry, i18n preference,
  PDF page probing); narrowing each one needs a per-site review of which exceptions the library can raise.
  How to fix: per module, replace `Exception` with the concrete exceptions (`OSError`, `ValueError`,
  `pypdf.errors.PdfReadError`, `pywintypes.com_error`, ...), add a test for the failure path, then remove
  the rule from `ignore`.
- **2026-12-05 – S110 / S112 (`try`-`except`-`pass` / `continue`), 16 places.** Why: the same fallbacks
  silently swallow errors; adding logging changes behaviour (there is no log file yet). How to fix: decide
  on a developer log (for example `logging` to `%LOCALAPPDATA%\PdfEditor\log.txt`), log in these handlers,
  then remove the rules from `ignore`.
- **2026-12-05 – UP042 (`ToolKind(str, Enum)` instead of `StrEnum`), `core/models.py`.** Why: `StrEnum`
  changes `str(ToolKind.X)` and f-string output from `ToolKind.X` to the value, which could change saved
  or displayed text. How to fix: check every `str()`/f-string use of `ToolKind`, switch to `StrEnum`, run
  the suite, remove the rule from `ignore`.
