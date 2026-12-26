"""
STEP 2 - EDA + TRAINING THE QUESTION-TYPE MODEL (Multinomial Naive Bayes)
=========================================================================
The model reads a student's question and predicts what KIND of answer
they want:

    definition   "What is overfitting?"            -> 1-2 defining sentences
    explanation  "How does gradient descent work?" -> a short connected paragraph
    list         "What are the types of ML?"       -> bullet points
    comparison   "Compare bagging and boosting"    -> two side-by-side groups
    summary      "Summarize the lecture"           -> the main points

Dataset: data/questions.csv - 250 questions written by hand for this
project (50 per type, many subjects so the model learns the question
*shape*, not the topic).

Run:   python train_model.py
Makes: models/intent_model.joblib   (the trained model)
       reports/metrics.json         (numbers shown in the app)
       reports/*.png                (EDA + evaluation charts)
"""

import json
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")  # draw charts to files, no window needed
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

from preprocessing import normalize_question

BASE = Path(__file__).parent
DATA_FILE = BASE / "data" / "questions.csv"
MODEL_FILE = BASE / "models" / "intent_model.joblib"
REPORTS = BASE / "reports"
LABELS = ["definition", "explanation", "list", "comparison", "summary"]

# Chart colours (taken from the app's palette)
INK, MUTED, RULE, OAK = "#1f1a16", "#5c524a", "#e2d9c9", "#7a4a26"
plt.rcParams.update({
    "font.size": 11, "axes.edgecolor": RULE, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": RULE, "grid.linewidth": 0.6,
    "axes.axisbelow": True, "figure.dpi": 120,
})


# ---------------------------------------------------------------- 1. load + clean
def load_data():
    df = pd.read_csv(DATA_FILE)
    before = len(df)
    df = df.dropna()                                   # remove empty rows
    df = df.drop_duplicates(subset="question")         # remove repeated questions
    df["clean"] = df["question"].apply(normalize_question)
    df["words"] = df["clean"].str.split().str.len()
    df["first_word"] = df["clean"].str.split().str[0]
    print(f"Loaded {before} rows -> {len(df)} after removing empty/duplicate rows")
    return df


# ---------------------------------------------------------------- 2. EDA
def run_eda(df):
    print("\n=== EDA ===")
    print("Questions per type:\n" + df["intent"].value_counts().to_string())
    print("\nAverage words per question:\n" + df.groupby("intent")["words"].mean().round(1).to_string())

    # Chart 1: is the dataset balanced?
    counts = df["intent"].value_counts().reindex(LABELS)
    fig, ax = plt.subplots(figsize=(7, 3.6))
    bars = ax.bar(counts.index, counts.values, color=OAK, width=0.55)
    ax.bar_label(bars, padding=3, color=INK)
    ax.set_title("Questions per type (balanced dataset)", loc="left", fontsize=13)
    ax.set_ylabel("questions")
    ax.grid(axis="x", visible=False)
    fig.tight_layout(); fig.savefig(REPORTS / "class_distribution.png"); plt.close(fig)

    # Chart 2: how long are the questions of each type?
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.boxplot([df[df.intent == l]["words"] for l in LABELS], tick_labels=LABELS,
               widths=0.5, patch_artist=True,
               boxprops=dict(facecolor="#f2ede3", color=OAK),
               medianprops=dict(color="#b42318", linewidth=2),
               whiskerprops=dict(color=OAK), capprops=dict(color=OAK),
               flierprops=dict(markeredgecolor=OAK))
    ax.set_title("Question length by type (words)", loc="left", fontsize=13)
    ax.set_ylabel("words")
    ax.grid(axis="x", visible=False)
    fig.tight_layout(); fig.savefig(REPORTS / "question_length.png"); plt.close(fig)

    # Chart 3: the first word is a strong clue ("what", "how", "compare", "list" ...)
    top_first = df["first_word"].value_counts().head(10).index
    table = pd.crosstab(df["first_word"], df["intent"]).reindex(index=top_first, columns=LABELS).fillna(0)
    fig, ax = plt.subplots(figsize=(7, 4.6))
    ax.imshow(table.values, cmap="Oranges", aspect="auto")
    ax.set_xticks(range(len(LABELS)), LABELS)
    ax.set_yticks(range(len(top_first)), top_first)
    for i in range(table.shape[0]):
        for j in range(table.shape[1]):
            v = int(table.values[i, j])
            if v:
                ax.text(j, i, v, ha="center", va="center",
                        color="white" if v > table.values.max() * 0.6 else INK)
    ax.set_title("First word of the question vs. type", loc="left", fontsize=13)
    ax.grid(False)
    fig.tight_layout(); fig.savefig(REPORTS / "first_words.png"); plt.close(fig)


# ---------------------------------------------------------------- 3. model
def build_model(alpha=1.0):
    """Bag of words (single words + word pairs) -> Multinomial Naive Bayes."""
    return Pipeline([
        ("vectorizer", CountVectorizer(ngram_range=(1, 2))),
        ("naive_bayes", MultinomialNB(alpha=alpha)),
    ])


def train():
    REPORTS.mkdir(exist_ok=True)
    MODEL_FILE.parent.mkdir(exist_ok=True)
    df = load_data()
    run_eda(df)

    X, y = df["clean"], df["intent"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42)  # 200 train / 50 test

    # Simple tuning: try a few smoothing values with 5-fold cross validation.
    print("\n=== Choosing alpha (Laplace smoothing) with 5-fold cross validation ===")
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    scores = {}
    for alpha in [0.1, 0.3, 0.5, 1.0]:
        scores[alpha] = cross_val_score(build_model(alpha), X_train, y_train, cv=folds).mean()
        print(f"alpha={alpha:<4} accuracy={scores[alpha]:.3f}")
    best_alpha = max(scores, key=scores.get)

    model = build_model(best_alpha).fit(X_train, y_train)
    predictions = model.predict(X_test)
    accuracy = accuracy_score(y_test, predictions)
    print(f"\n=== Test set (50 unseen questions) ===\nAccuracy: {accuracy:.3f}")
    print(classification_report(y_test, predictions, labels=LABELS, zero_division=0))

    # Chart 4: confusion matrix (rows = true type, columns = predicted type)
    cm = confusion_matrix(y_test, predictions, labels=LABELS)
    fig, ax = plt.subplots(figsize=(6, 5))
    ax.imshow(cm, cmap="Oranges")
    ax.set_xticks(range(5), LABELS, rotation=30, ha="right")
    ax.set_yticks(range(5), LABELS)
    ax.set_xlabel("predicted type"); ax.set_ylabel("true type")
    for i in range(5):
        for j in range(5):
            ax.text(j, i, cm[i, j], ha="center", va="center",
                    color="white" if cm[i, j] > cm.max() * 0.6 else INK)
    ax.set_title(f"Confusion matrix (test accuracy {accuracy:.0%})", loc="left", fontsize=13)
    ax.grid(False)
    fig.tight_layout(); fig.savefig(REPORTS / "confusion_matrix.png"); plt.close(fig)

    # The words Naive Bayes finds most typical for each type (good for the viva).
    vec, nb = model.named_steps["vectorizer"], model.named_steps["naive_bayes"]
    vocab = np.array(vec.get_feature_names_out())
    top_words = {label: vocab[np.argsort(nb.feature_log_prob_[i])[::-1][:8]].tolist()
                 for i, label in enumerate(nb.classes_)}

    # Final model: retrain on ALL 250 questions so it learns from every example.
    final_model = build_model(best_alpha).fit(X, y)
    joblib.dump(final_model, MODEL_FILE)

    report = classification_report(y_test, predictions, labels=LABELS, output_dict=True, zero_division=0)
    metrics = {
        "model": "Multinomial Naive Bayes (bag of words, 1-2 word n-grams)",
        "dataset_size": int(len(df)),
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "alpha": best_alpha,
        "cv_accuracy": round(float(scores[best_alpha]), 3),
        "test_accuracy": round(float(accuracy), 3),
        "per_class_f1": {l: round(report[l]["f1-score"], 3) for l in LABELS},
        "top_words": top_words,
        "vocabulary_size": int(len(final_model.named_steps["vectorizer"].vocabulary_)),
    }
    (REPORTS / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(f"Saved model -> {MODEL_FILE.relative_to(BASE)}  and charts -> reports/")
    return metrics


if __name__ == "__main__":
    train()
