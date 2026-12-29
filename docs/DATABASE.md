# Database

PostgreSQL, with the schema managed by Alembic in `backend/migrations`. The app migrates on every start.

```mermaid
erDiagram
    clinicians ||--o{ children : "looks after"
    children ||--o{ assessments : has
    assessments ||--o{ responses : contains
    clinicians |o--o{ audit_log : causes
```

| Table | Holds |
|---|---|
| `clinicians` | Accounts, with an Argon2 password hash |
| `children` | Name, date of birth, guardian, date of consent, background, the friend picked for the interview (`avatar`) |
| `assessments` | One interview: status, suggested cause, shares for each cause, the clinician's cause and notes |
| `responses` | One answer: question text, transcript, cause, probabilities, evidence, safeguarding flags |
| `audit_log` | Who did what to which record, without names or answers |

## Rules the database enforces

- One answer per question: `UNIQUE (assessment_id, question_id)`.
- One open interview per child: a partial unique index `WHERE status = 'in_progress'`.
- Causes, confidence levels and statuses are limited by `CHECK` constraints.
- `completed_at` is set exactly when an interview is finished, `reviewed_at` exactly when it is signed off.
- Consent cannot be dated before the child's birth.

`responses` stores the text of the question, so old reports stay correct if the questions change. `probabilities`, `evidence`, `flags` and `shares` are `JSONB` because they are always read as a whole.

New migration: set `DATABASE_URL`, then run `python -m alembic revision --autogenerate -m "..."` in `backend/`.
