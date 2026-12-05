# Real-World Example: W3C CCG Weekly Call (2025-04-01)

This folder demonstrates all three output modes (`narrative`, `inductive`, `brief`) generated from a **real, publicly licensed ~66 KB meeting transcript** using `prep_transcript.py` (7 overlapping chunks) and `md2docx.py --lang en --check --strict-lint`.

## Source & License Attribution

- **Meeting:** W3C Credentials Community Group (CCG) Weekly Teleconference — *Identity in AT Protocol* (2025-04-01)
- **Official Archive:** https://w3c-ccg.github.io/meetings/2025-04-01/
- **Source Repository:** https://github.com/w3c-ccg/meetings/tree/gh-pages/2025-04-01
- **License:** [W3C Software and Document License (2015)](https://www.w3.org/Consortium/Legal/2015/copyright-software-and-document). Derivative minutes are provided solely as formatting and workflow examples for `meeting-minutes` and do not imply endorsement by W3C, W3C CCG, or Bluesky.

## Files

| Mode | Markdown | Word export command |
|---|---|---|
| Narrative | [narrative.md](narrative.md) | `python scripts/md2docx.py examples/w3c-ccg-2025-04-01/narrative.md out_narrative.docx --lang en --check --strict-lint --mode narrative` |
| Inductive (default) | [inductive.md](inductive.md) | `python scripts/md2docx.py examples/w3c-ccg-2025-04-01/inductive.md out_inductive.docx --lang en --check --strict-lint --mode inductive` |
| Brief | [brief.md](brief.md) | `python scripts/md2docx.py examples/w3c-ccg-2025-04-01/brief.md out_brief.docx --lang en --check --strict-lint --mode brief` |

*(Generated `.docx` binaries are git-ignored by default; run the commands above to regenerate A4 Word files locally.)*
