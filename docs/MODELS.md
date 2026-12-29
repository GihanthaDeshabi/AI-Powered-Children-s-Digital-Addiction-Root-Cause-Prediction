# Models and data

| Step | Model | Notes |
|---|---|---|
| Speech to text | NVIDIA `parakeet-tdt-0.6b-v2` through onnx-asr, 8-bit, on the CPU | [Licence CC-BY-4.0](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v2) |
| Meaning of an answer | `BAAI/bge-small-en-v1.5`, 384 numbers per answer | ONNX, no graphics card needed |
| Category | Logistic regression, 8 classes | [`classifier.npz`](../backend/app/ml/model), only a few kilobytes |
| Voices of the eight friends | Recorded in advance with Kokoro, four voices raised in pitch | [make_question_audio.py](../scripts/make_question_audio.py) |

## Speech recognition

The recordings come from the test part of [speechocean762](https://huggingface.co/datasets/mispeech/speechocean762): sentences read aloud by native speakers of Mandarin. Only speakers aged 6 to 12 were used. "Wrong words" is the word error rate: words that are missing, added or different, divided by the words in the sentence.

| Model, same 60 recordings | Wrong words | Mean time |
|---|---|---|
| Whisper small.en, 8-bit | 40.5% | 3.1 s |
| Parakeet 0.6B v2, 8-bit | 30.1% | 0.3 s |
| Parakeet with prepared audio | 24.9% | 0.5 s |

Whisper large-v3-turbo was stopped: it took more than ten seconds per recording on the test laptop, so its accuracy is unknown.

**Preparing the audio.** Every recording is brought to the same loudness, with half a second of silence on both sides. This was compared with slower and lower versions of the voice and with voting between versions, on 75 recordings (some are also among the 60 above). One half of the speakers was used to choose, the other half to check:

| | Speakers for choosing | Other speakers |
|---|---|---|
| Unchanged recording | 26.6% | 20.6% |
| Even loudness and silence | 21.7% | **14.2%** |
| Best combination with slower versions | 18.9% | 14.9% |

The combinations did not help the other speakers, so they are not used.

**Certainty.** The model gives a probability for every piece of a word, and the average is shown in the report. Recordings above 90% had 9% wrong words. Between 70% and 80% it was 46% (only seven recordings), so below 80% the friend asks the child to say it again, and the report marks the answer.

**Recording.** The browser's noise suppression is off, because it is made for calls and can remove quiet syllables, and recording goes on for 0.45 seconds after the tap. These two choices were not measured.

**Not covered:** children under six, spontaneous answers and other accents. On 20 synthetic adult voices both models were almost perfect (2.7% for Whisper, 3.8% for the current setup).

## How one answer is analysed

1. Fillers ("um") and repeated words are removed. The stored transcript keeps them.
2. A bare "yes" or "no" gets the meaning set for its question in [questions.py](../backend/app/questions.py), always with low confidence.
3. Otherwise the classifier gives a probability for each category. If word patterns match, they count for 30%. That weight was chosen by cross-validation.
4. If no category reaches 38%, the answer is uncertain. High confidence starts at 75%, medium at 55%.
5. The evidence is the matching phrase. Without a match, it is the part whose removal lowers the probability most.

## How an interview is combined

Uncertain answers are left out and the others are averaged. The confidence depends on the share of the first cause and its lead over the second: high from 50% with a lead of 25 points, medium from 35% with a lead of 10. Below that the picture is "mixed". These limits are judgements and have not been checked against clinical decisions.

## Data

- `ml/phrases.py`: 268 hand-written templates. `ml/generate_dataset.py` fills in games, places and people, and adds fillers, repetitions and contractions. The output is the same on every run.
- `ml/data/training.csv`: `group` (the template), `age_group`, `question_id`, `topic`, `answer`, `label`.
- `ml/data/evaluation.csv`: 93 sentences written separately in different wording.

Train again with `python scripts/dev.py train`; add `--errors` to list the wrong answers. The figures are saved in `backend/app/ml/model/metrics.json` and shown in the app under **How results are calculated**.

## Where it goes wrong

- Indirect answers: "The kids go off together and I'm standing there" is not recognised as loneliness.
- Two causes in one sentence: "There's an essay due and I can't face it" becomes stress, not avoidance.
- Sarcasm and jokes.

The most useful next step is a set of real, consented answers that several clinicians have labelled independently.
