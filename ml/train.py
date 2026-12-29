"""Trains and evaluates the answer classifier.

    python ml/train.py

Cross-validation keeps all variants of a template in the same fold. The evaluation file is only
used for the final figures, never to choose a setting.
"""

import csv
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.pipeline import make_pipeline

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.causes import LABELS  # noqa: E402
from app.ml import classifier, rules  # noqa: E402
from app.questions import BY_ID  # noqa: E402


def read(name: str) -> list[dict]:
    with (ROOT / "ml" / "data" / name).open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


def hybrid(model: np.ndarray, rows: list[dict]) -> np.ndarray:
    return np.array(
        [classifier.blend(p, r["answer"], BY_ID[r["question_id"]]) for p, r in zip(model, rows, strict=True)]
    )


def final_labels(probabilities: np.ndarray) -> list[int]:
    return [LABELS.index(classifier.decide(p)) for p in probabilities]


def scores(truth, predicted) -> dict:
    return {
        "accuracy": round(float(accuracy_score(truth, predicted)), 3),
        "macro_f1": round(float(f1_score(truth, predicted, average="macro")), 3),
    }


def main() -> None:
    train, held_out = read("training.csv"), read("evaluation.csv")
    y = np.array([LABELS.index(r["label"]) for r in train])
    y_eval = np.array([LABELS.index(r["label"]) for r in held_out])
    groups = [r["group"] for r in train]
    text = [rules.clean(r["answer"]) for r in train]
    text_eval = [rules.clean(r["answer"]) for r in held_out]
    x, x_eval = classifier.embed(text), classifier.embed(text_eval)
    folds = list(StratifiedGroupKFold(5, shuffle=True, random_state=1).split(x, y, groups))

    baseline = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True), LogisticRegression(alpha=0.1, max_iter=2000)
    )
    model = LogisticRegression(alpha=0.1, max_iter=2000)
    cv_baseline = cross_val_predict(baseline, text, y, cv=folds)
    cv_model = cross_val_predict(model, x, y, cv=folds, method="predict_proba")
    cv_hybrid = hybrid(cv_model, train)

    model.fit(x, y)
    baseline.fit(text, y)
    eval_model = model.predict_proba(x_eval)
    eval_hybrid = hybrid(eval_model, held_out)
    predicted = final_labels(eval_hybrid)

    precision, recall, f1, support = precision_recall_fscore_support(
        y_eval, predicted, labels=range(len(LABELS)), average=None, zero_division=0
    )
    bands = {}
    top = eval_hybrid.max(axis=1)
    for band in ("high", "medium", "low"):
        rows = [i for i in range(len(held_out)) if classifier.confidence_for(top[i]) == band]
        right = sum(bool(predicted[i] == y_eval[i]) for i in rows)
        bands[band] = {"answers": len(rows), "correct": right}

    metrics = {
        "trained_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "embedding_model": classifier.EMBEDDER,
        "training_rows": len(train),
        "training_templates": len(set(groups)),
        "evaluation_rows": len(held_out),
        "cross_validation": {
            "word_counts": scores(y, cv_baseline),
            "embeddings": scores(y, cv_model.argmax(axis=1)),
            "embeddings_and_rules": scores(y, final_labels(cv_hybrid)),
        },
        "evaluation": {
            "word_counts": scores(y_eval, baseline.predict(text_eval)),
            "embeddings": scores(y_eval, eval_model.argmax(axis=1)),
            "embeddings_and_rules": scores(y_eval, predicted),
        },
        "per_label": {
            label: {
                "precision": round(float(precision[i]), 3),
                "recall": round(float(recall[i]), 3),
                "f1": round(float(f1[i]), 3),
                "answers": int(support[i]),
            }
            for i, label in enumerate(LABELS)
        },
        "confidence_bands": bands,
        "labels": LABELS,
        "confusion": confusion_matrix(y_eval, predicted, labels=range(len(LABELS))).tolist(),
    }
    classifier.MODEL_DIR.mkdir(exist_ok=True)
    np.savez_compressed(
        classifier.MODEL_DIR / "classifier.npz",
        coef=model.coef_.astype(np.float32),
        intercept=model.intercept_.astype(np.float32),
        labels=np.array(LABELS),
    )
    (classifier.MODEL_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    for part in ("cross_validation", "evaluation"):
        for name, values in metrics[part].items():
            print(f"{part:17} {name:21} accuracy {values['accuracy']:.3f}  macro F1 {values['macro_f1']:.3f}")
    print("confidence bands:", bands)
    if "--errors" in sys.argv:
        for row, guess, p in zip(held_out, predicted, top, strict=True):
            if LABELS[guess] != row["label"]:
                print(f"  {row['label']:>10} -> {LABELS[guess]:<10} {p:.2f}  {row['answer']}")


if __name__ == "__main__":
    main()
