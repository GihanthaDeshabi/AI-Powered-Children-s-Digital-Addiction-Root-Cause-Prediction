# Testing

| Command | Covers |
|---|---|
| `python scripts/dev.py test` | Backend, against a separate database `digital_behaviour_test` |
| `python scripts/dev.py e2e` | The running app in a real browser |
| `.venv/Scripts/ruff check .` | Python style and common mistakes (Linux: `.venv/bin/ruff`) |
| `npm run lint`, `npm run typecheck` in `frontend/` | Frontend |

**Backend:** clear answers for every category, yes and no in context, safeguarding phrases, how answers are combined, the whole workflow, correcting and signing off, access to another clinician's records, sign-in limits, damaged and silent recordings, CSV formulas, database constraints.

**Browser:** Chromium plays [answer.wav](../frontend/tests/fixtures/answer.wav), a synthetic voice, as the microphone. One test adds a child, speaks an answer that is really transcribed, continues after a reload, corrects, signs off and deletes. The others check sign-in, filters, WCAG 2.1 AA rules in both themes, and that every page fits a phone.

The browser tests use the demo data and remove what they add. Run `python scripts/dev.py seed` if a test was interrupted.
