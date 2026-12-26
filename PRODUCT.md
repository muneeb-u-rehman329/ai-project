# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

- Frontend: React with plain JavaScript (Vite). Required by the user: a separate React app for the UI.
- Backend: Python + Flask (user chose it), scikit-learn for the models.
- Answer generation: delegated. Chosen: extractive generation (answers are built from sentences copied out of the uploaded notes, never written freely), because it is small, offline, cannot invent facts, and is easy to explain in a viva.

## Users

University students revising their own lecture notes and PDFs, mostly on a laptop, often close to exams. A second, real audience: the examiner at the student's viva, who watches the app demoed (often on a projector) and asks how each part works.

## Product Purpose

AskMyNotes is an AI study assistant inspired by Google NotebookLM. Students upload lecture notes or PDFs and chat with them; every answer cites the exact source and page. It also auto-generates a summary, suggested questions, a study guide and a quiz from the uploaded material. Success: a student gets a correct, cited answer from their own notes in seconds, and the builder can explain every step of the pipeline in a viva.

## Positioning

Answers are stitched from the student's own sentences and pinned to the page they came from. When the notes don't contain the answer, the app says so instead of guessing. The pipeline is small and transparent enough that each step (preprocessing, TF-IDF, KNN retrieval, Naive Bayes question-type classification, extractive answer) can be shown and explained.

## Operating Context

- Inputs: PDF, TXT and Markdown lecture notes uploaded by the student.
- Retrieval-Augmented Generation: notes are split into page-aware chunks, vectorised with TF-IDF, and retrieved with k-Nearest Neighbours (cosine distance).
- A Multinomial Naive Bayes model, trained on a small labelled question dataset with EDA, predicts the question type (definition, explanation, list, comparison, summary) to shape the answer.
- Runs locally: Flask API on the student's machine, React UI in the browser. No API keys, no internet needed after install.

## Capabilities and Constraints

- Chat with notes, with numbered citations (source + page) that open the passage they came from.
- Summary, suggested questions, study guide and multiple-choice quiz generated from the sources.
- Must stay very simple: the user has to defend the whole project in a viva. Prefer fewer files, fewer dependencies and readable code over cleverness.
- Only the two models above (KNN + Naive Bayes). No large language model.

## Evidence on Hand

- No real user data, testimonials or benchmarks. A synthetic sample lecture-notes PDF is generated for demos and must be labelled as sample material.
- The question-type dataset is hand-written for this project and must be described as such.

## Product Principles

1. Grounded over fluent: every sentence in an answer comes from the notes and carries its citation.
2. Show the working: the pipeline (question type, retrieved passages, similarity scores) is visible, not hidden.
3. Honest refusal: when nothing relevant is found, say so.
4. Simple enough to explain end to end.
