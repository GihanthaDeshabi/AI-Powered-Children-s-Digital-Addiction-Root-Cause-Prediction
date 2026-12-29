# Architecture

One FastAPI process serves the API and the built React app. The models are loaded once, in a background thread at startup.

## The workflow

1. **Start.** `POST /api/assessments` creates an interview with the questions for the child's age, or returns the one that is still open.
2. **Answer.** The browser records WebM or MP4 audio and sends it to `PUT /answers/{question}/audio`. The backend decodes it in memory, transcribes it, analyses the text and stores the result. The response holds only the transcript, because the child may be looking at the screen.
3. **Complete.** The informative answers are averaged into a suggested cause, a confidence level and an outcome.
4. **Review.** The clinician can correct a transcript, which recalculates the result, choose another cause and write notes. The suggested cause is always kept next to the clinician's own.
5. **Sign off.** The report becomes read-only. It can still be deleted.

```mermaid
stateDiagram-v2
    [*] --> in_progress: start
    in_progress --> completed: complete
    completed --> completed: correct, save draft
    completed --> reviewed: sign off
```

The slow work (speech and analysis) runs before the row lock is taken, so a transcription never holds a database transaction open. The status is checked again under the lock.

## Privacy

- Audio is held in memory, never written to disk, and gone after the request. There is no column for it.
- After the first download of the models, the app makes no calls to other services.
- A child cannot be added without the guardian's name and the date of consent.
- Deleting a child deletes every interview through foreign keys. The audit log keeps only the action, the time and the record's ID.

## Security

- Passwords are hashed with Argon2. Sessions are signed tokens in a cookie that scripts cannot read and that other sites cannot send (`HttpOnly`, `SameSite=Strict`). Changing the password ends other sessions.
- Eight failed sign-ins for an account or address block it for 15 minutes.
- Every query is limited to the signed-in clinician. Records of others return 404, as if they did not exist.
- A content security policy allows only the app's own scripts. CSV cells that look like formulas are disarmed.

## Trade-offs

| Decision | Reason | Cost |
|---|---|---|
| Models on this computer | Recordings of children stay in the clinic, no running costs | Slower than a cloud service, 720 MB download |
| One process instead of microservices | One small app, one team. Easy to run and debug | Speech and API share a machine |
| Linear classifier on sentence embeddings | Trains in under a minute, small, explainable | A larger fine-tuned model could score higher with real data |
| Failed sign-ins counted in memory | No extra service | The count is lost on restart and not shared between processes |
