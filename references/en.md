# English Operating Guide

Turn a meeting transcript into formal minutes. Output language follows the meeting language; use this guide when the meeting is in English (or mostly English).

## 1. Pick a mode

| Mode | Audience | What it keeps | Target length |
|---|---|---|---|
| `narrative` | internal archive, handover | who raised what, who pushed back, how it was decided | 10–20% of transcript |
| `inductive` (**default**) | review, revision checklist | problem → decision → action, zero personal names | 8–15% of transcript |
| `brief` | chat thread, personal todo | numbered conclusions + action items | ≤400 words, 5–15 items |

Default to `inductive` unless the user asks for "archive / who said what" (`narrative`) or "summary / just the points / action items" (`brief`).

## 2. Core rules

1. **Only what was said.** Never invent decisions, dates, owners, or figures. Flag uncertain or conflicting items as "to confirm" (or "TBD").
2. **Hard on the work, soft on the person.** State material defects plainly; strip names when recording criticism.
3. **By topic, not by timeline.** Group into 3–9 topics (or follow slide/section order for page-by-page reviews).
4. **Bold sparingly, two levels.** `**text**` = black bold; `==text==` = blue bold (`#0000FF`). Keep total body emphasis ≤10 spans.
5. **Evidence-based de-AI style, no destructive edits.** Cut filler transitions (`Furthermore`, `Moreover`, `In conclusion`, `It is worth noting that`, `Delve into`, `Leverage`), empty colons, and generic praise that hides concrete numbers already in the text. Do **not** artificially vary sentence lengths, inject slang, drop qualifiers (`likely`, `tentative`, `TBD`), or rewrite clean sentences.

## 3. Structures

### Narrative / Inductive

```markdown
# Project — Meeting topic (date)

## Summary
2–3 sentences: why it met and where it landed.

## Discussion
### 1. Topic
Inductive: problem → decision → action (zero names, titles, or internal codes).
Narrative: who raised → who pushed back → conclusion (keep key quotes).

## Next steps
**Action:** verb-first task (owner, deadline)

**To confirm:** unresolved disagreements, conflicting numbers, or items needing follow-up (omit if none)
```

### Brief

```markdown
# Meeting topic (date)

## Key points
1. ...

## Next steps
1. Action — Owner (deadline or TBD)
```

## 4. Workflow (including long meetings)

Always invoke bundled scripts via `<SKILL_DIR>/scripts/...` (never assume CWD is the skill directory).

0. **Find project context first.** Search the workspace for previous minutes, decks, glossaries, and progress notes so terms and prior decisions line up. If missing, ask where the project lives.
1. **Inspect & measure the transcript.** For `.txt`, `.md`, `.srt`, or `.docx` transcripts:
   ```bash
   python <SKILL_DIR>/scripts/prep_transcript.py transcript.md
   ```
2. **Extract without dropping details.**
   - **Short transcripts (≤15,000 chars):** read in full; verify names, numbers, and terms against source material.
   - **Long transcripts (>15,000 chars, typical 1–3 hour meetings):** `prep_transcript.py` splits the file into ~10,000-char overlapping chunks with a `manifest.md` checklist. Read every chunk in order and record an **issue ledger** (`topic/page | evidence | decision/action | figures/dates | open questions`), merge by topic, then verify (a) full coverage including the final third, (b) consistent numbers/dates, and (c) every action item and open question captured under `Next steps`. Delete the temporary chunk folder afterward.
3. **Draft** in Markdown following the chosen mode.
4. **Read-only lint & minimal fixes:**
   ```bash
   python <SKILL_DIR>/scripts/md2docx.py draft.md --lang en --lint-only --mode inductive
   ```
   Fix only flagged spots; leave clean text untouched.
5. **Export & verify A4 `.docx`:**
   ```bash
   python <SKILL_DIR>/scripts/md2docx.py draft.md out.docx --lang en --check --lint --mode inductive
   ```
6. **File naming:** `{date}_{topic}_minutes.docx` in the user-specified folder (default current directory).

## 5. Word formatting (`--lang en`)

- **Page:** A4 (`210 × 297 mm`), margins `25.4 mm` top/bottom, `31.8 mm` left/right.
- **Typography:** Times New Roman throughout, 12pt body, 16pt bold title/H1, 14pt bold H2, exact 28pt line spacing, no first-line indent, 6pt space after paragraphs.
- **Navigation:** H1 and H2 write OOXML `w:outlineLvl` (`0` / `1`) with `keep_with_next`, so Word's Navigation Pane works out of the box.
- **Dependencies:** `python-docx >= 1.0` only (no pandoc, no LibreOffice).
