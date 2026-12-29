# Digital Behaviour Assessment

**Voice interviews that help clinicians understand why a child uses screens.** A FastAPI backend, PostgreSQL, a React frontend and language models that run on your own computer, built around one question: is this ordinary interest in technology, or a sign of something deeper?

![Overview](docs/images/overview.png)

| | |
|---|---|
| ![Friends](docs/images/friends.png) The child picks one of eight friends to talk with | ![Interview](docs/images/interview.png) The friend asks the questions out loud and listens |
| ![Children](docs/images/children.png) Every child is shown with the chosen friend | ![Report](docs/images/report.png) The clinician sees the evidence, then decides |
| ![Compare](docs/images/child.png) Two interviews of the same child, side by side | ![Dark mode](docs/images/overview-dark.png) Dark mode |

## What it does

- **Interview:** the child picks a friend, one of four girls and four boys with their own voices, who asks ten questions for the age group (3-5, 6-8 or 9-12). The child answers by voice, and can repeat or skip. When the recognition is unsure, the friend asks to hear the answer again. An interrupted interview continues where it stopped.
- **Analysis:** speech becomes text, and each answer is placed in one of seven causes or marked as uncertain, with a confidence level and the words that led to it.
- **Report:** a suggested cause, the share of evidence for each cause, and topics to explore next. Print, save as PDF or export as CSV.
- **Review:** the clinician corrects transcripts, agrees or chooses another cause, adds notes and signs off. A signed report can no longer change.
- **Safeguarding:** statements that suggest harm are shown above everything else.
- **Children:** records with parental consent, search, history and comparison over time.

The seven causes: normal interest, limited parental attention, loneliness, boredom, peer or family influence, stress, and avoidance.

## What is interesting inside

| Problem | Solution | Where |
|---|---|---|
| Recordings of children are sensitive | Transcribed in memory on this computer, never stored or sent anywhere | [speech.py](backend/app/ml/speech.py) |
| Children speak softly and stop the recording too early | Even loudness, silence around the words and a short tail after the tap | [speech.py](backend/app/ml/speech.py), [recorder.ts](frontend/src/lib/recorder.ts) |
| A clinician has to see why | Every result quotes the phrases that led to it | [classifier.py](backend/app/ml/classifier.py) |
| "Yes" means nothing on its own | A bare yes or no is read together with its question | [rules.py](backend/app/ml/rules.py) |
| A guess can look like a finding | Weak results become "uncertain". Fewer than four informative answers give no cause | [classifier.py](backend/app/ml/classifier.py) |
| Similar training sentences inflate the score | All variants of a template stay in the same cross-validation fold | [train.py](ml/train.py) |
| Two tabs start the same interview | A partial unique index allows one open interview per child | [models.py](backend/app/models.py) |

## Run it

You need [Python 3.12+](https://www.python.org/downloads/), [Node.js 22+](https://nodejs.org/) and [PostgreSQL 14+](https://www.postgresql.org/download/) installed.

```
python scripts/dev.py start
```

On Windows you can also double-click `start.bat`. The first start installs packages, downloads the models (about 720 MB), creates the database, loads demo data and builds the frontend. Then open **http://localhost:8010** and allow the microphone.

Sign in with `doctor@clinic.example` and the `DEMO_PASSWORD` from `.env` (by default `Clinic!2026`).

Your existing PostgreSQL databases are not touched: the app uses the installed programs to run its own small server on port 5450, with its files in `.local/`. To use your own server instead, see `.env.example`.

| Command | |
|---|---|
| `python scripts/dev.py start --dev` | Reload while you change code, on http://localhost:5173 |
| `python scripts/dev.py stop` | Stop from another terminal (or press `Ctrl C`) |
| `python scripts/dev.py user EMAIL "FULL NAME"` | Add a clinician, or set a new password |
| `python scripts/dev.py seed` | Delete everything and load the demo data again |
| `python scripts/dev.py clear` | Delete all data except the demo account |
| `python scripts/dev.py db` | Show every table and its row count; `db children` shows the newest rows |
| `python scripts/dev.py train` | Generate the training data and train the classifier |
| `python scripts/dev.py test` | Backend tests |
| `python scripts/dev.py e2e` | Browser tests, while the app is running (once before: `npx playwright install chromium` in `frontend/`) |

API documentation with Swagger: http://localhost:8010/api/docs, after you have signed in to the app.

**Port already in use?** Set `WEB_PORT` in `.env`. **Something failed?** Look in `.local/logs/`.

### Look inside the database

To browse the tables in pgAdmin, start the app, choose **Register > Server** and enter host `127.0.0.1`, port `5450`, user `postgres` and the `POSTGRES_ADMIN_PASSWORD` from `.env`. The database is `digital_behaviour`.

## Architecture

```mermaid
flowchart LR
    B[Browser<br/>React] -- "recording, HTTP" --> A[FastAPI]
    subgraph This computer
    A --> W[Parakeet<br/>speech to text]
    W --> E[Sentence model<br/>+ logistic regression]
    E --> R[Rules<br/>yes/no, phrases, safeguarding]
    R --> S[Combine answers,<br/>write report]
    S --> D[(PostgreSQL)]
    end
```

**Stack:** Python, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL, NVIDIA Parakeet speech recognition (onnx-asr), bge-small sentence embeddings, scikit-learn, pytest · React 19, TypeScript, Vite, Tailwind CSS 4, Radix UI, TanStack Query, Playwright

## Speech recognition

Measured on the same 60 recordings of children aged 6 to 12 who read English sentences aloud and are not native speakers:

| Model | Wrong words | Sentences without a mistake | Time per answer |
|---|---|---|---|
| Whisper small.en (used before) | 40.5% | 15 of 60 | 3.1 s |
| Parakeet 0.6B | 30.1% | | 0.3 s |
| **Parakeet 0.6B with prepared audio (used)** | **24.9%** | **26 of 60** | **0.5 s** |

These are hard recordings. How this was measured: [Models and data](docs/MODELS.md#speech-recognition).

## Training data and accuracy

[training.csv](ml/data/training.csv) has 2,144 answers generated from 268 hand-written templates in [phrases.py](ml/phrases.py). [evaluation.csv](ml/data/evaluation.csv) has 93 separate sentences that were not used for training or for choosing settings.

| Method | Cross-validation, macro F1 | Evaluation set, accuracy |
|---|---|---|
| Word counts (baseline) | 0.59 | 61% |
| Sentence model | 0.83 | 78% |
| **Sentence model and rules (used)** | **0.87** | **78%** |

On the evaluation set, 39 of the 40 answers shown with high confidence were right, 22 of 29 with medium and 12 of 24 with low.

**All of these sentences were written for this project. None comes from a real child**, so real answers are likely to give lower figures.

## Documentation

- [Architecture](docs/ARCHITECTURE.md): the workflow, privacy, security, trade-offs
- [Database](docs/DATABASE.md): tables, constraints, indexes
- [Models and data](docs/MODELS.md): how a result is made, how to train again, errors
- [Testing](docs/TESTING.md): what is tested and how to run it

## Known limitations

- This is a student project and not a medical device. It gives a second opinion, not a diagnosis, and no clinic has validated it.
- About one word in four was wrong in recordings of children who are not native speakers. Children under six and free conversation were not measured. Check the transcripts before you sign off.
- The safeguarding alert looks for certain phrases and can miss a disclosure.
- English only. Answers are transcribed one at a time, usually in about a second on a laptop.
- The app runs on one computer. For use over a network it needs HTTPS (`COOKIE_SECURE=true`), because browsers only allow the microphone on secure pages, as well as backups and disk encryption.

All children, families and clinicians in the demo data are fictional.
