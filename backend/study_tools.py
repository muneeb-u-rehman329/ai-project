"""
STEP 4 - STUDY TOOLS (Studio panel)
===================================
Everything here is built only from sentences in the student's notes.

  summarize()            centroid summary: keep the sentences closest to the
                         "average meaning" (mean TF-IDF vector) of each source
  glossary()             sentences that define something: "X is a ..."
  suggested_questions()  questions the notes can answer (checked with retrieval)
  study_guide()          overview + key terms + key points + review questions
  make_quiz()            fill-in-the-blank multiple choice from definition sentences
"""

import random
import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from preprocessing import is_heading, tokenize, word_count

DEFINITION = re.compile(
    r"^(an?\s+|the\s+)?([A-Za-z][\w\-]*(?:\s+[\w\-()]+){0,3}?)\s+"
    r"(?:is|are|refers to|means|stands for|is called|is known as|happens when)\s+"
    r"(?:an?\b|the\b|when\b|used\b|one\b|how\b|very\b|term\b|\w+ing\b)", re.I)
NOT_TERMS = {"it", "this", "that", "there", "these", "they", "which", "what", "each", "one", "here",
             "data", "result", "goal", "idea", "example", "reason", "answer", "model"}
LIST_PHRASE = re.compile(
    r"\b(types|kinds|advantages|disadvantages|steps|stages|properties|features|applications|"
    r"examples|uses|limitations|layers|ways) of ([a-z][a-z\- ]{2,40}?)(?=[,.;:]| is\b| are\b| include| -|$)", re.I)
HOW_WORDS = re.compile(r"\b(algorithm|method|technique|process|protocol|system|classifier|model|trick)\b", re.I)


def content_sentences(chunks):
    """Every distinct, full sentence in the chunks (no headings, no fragments), in note order."""
    seen, out = set(), []
    for chunk in chunks:
        for position, sentence in enumerate(chunk["sentences"]):
            if (6 <= word_count(sentence) <= 45 and not is_heading(sentence)
                    and sentence.lower() not in seen and not sentence.endswith(":")):
                seen.add(sentence.lower())
                out.append({"text": sentence, "chunk": chunk, "position": position})
    return out


def central_sentences(chunks, n):
    """Centroid method for ONE source: the n sentences most similar to the average sentence."""
    sentences = content_sentences(chunks)
    if len(sentences) <= n:
        return sentences
    vectorizer = TfidfVectorizer(tokenizer=tokenize, token_pattern=None, lowercase=False)
    X = vectorizer.fit_transform([s["text"] for s in sentences])
    centroid = np.asarray(X.mean(axis=0))                 # the "average sentence" of the notes
    scores = cosine_similarity(X, centroid).ravel()
    chosen = []
    for i in np.argsort(-scores):
        if any(cosine_similarity(X[i], X[j])[0, 0] > 0.5 for j in chosen):
            continue                                       # too similar to one we already took
        chosen.append(i)
        if len(chosen) == n:
            break
    return [sentences[i] for i in sorted(chosen)]          # back in the order of the notes


def summarize(chunks, n=5):
    """Summary of several sources: each source gets sentences in proportion to its size (at least 1)."""
    by_source = {}
    for c in chunks:
        by_source.setdefault(c["source_id"], []).append(c)
    total = sum(len(c["text"]) for c in chunks) or 1
    summary = []
    for group in by_source.values():
        share = max(1, round(n * sum(len(c["text"]) for c in group) / total))
        summary += central_sentences(group, share)
    return summary


def glossary(chunks, limit=12):
    entries, seen = [], set()
    for s in content_sentences(chunks):
        match = DEFINITION.match(s["text"])
        if not match:
            continue
        article, term = (match.group(1) or "").strip().lower(), match.group(2).strip()
        if term.lower() in NOT_TERMS or term.lower() in seen or " and " in term or len(term) < 2:
            continue
        seen.add(term.lower())
        entries.append({"term": term, "article": article, "definition": s["text"], **cite(s)})
        if len(entries) == limit:
            break
    return entries


def cite(sentence):
    """Where a sentence comes from (used by the UI to open the source page)."""
    chunk = sentence["chunk"]
    return {"source_id": chunk["source_id"], "page": chunk["page"], "quote": sentence["text"],
            "passage": " ".join(s for s in chunk["sentences"] if not is_heading(s))}


def nice(term):
    """Lowercase a term for use inside a sentence, but keep names like TF-IDF or Naive Bayes."""
    return term if re.search(r"[A-Z]", term[1:]) else term.lower()


def round_robin(entries):
    """Mix entries from different sources: 1st of each source, then 2nd of each source, ..."""
    groups = {}
    for e in entries:
        groups.setdefault(e["source_id"], []).append(e)
    mixed, i = [], 0
    while any(i < len(g) for g in groups.values()):
        mixed += [g[i] for g in groups.values() if i < len(g)]
        i += 1
    return mixed


def suggested_questions(library, source_ids=None, n=6):
    chunks = library.selected_chunks(source_ids)
    gloss = round_robin(glossary(chunks, limit=30))
    by_type = {"definition": [], "list": [], "comparison": [], "explanation": [], "summary": []}

    for e in gloss:
        article = f"{e['article']} " if e["article"] else ""
        by_type["definition"].append(f"What is {article}{nice(e['term'])}?")
        if HOW_WORDS.search(e["definition"]):
            by_type["explanation"].append(f"How does {article}{nice(e['term'])} work?")
    for s in content_sentences(chunks):
        for kind, thing in LIST_PHRASE.findall(s["text"]):
            by_type["list"].append(f"What are the {kind.lower()} of {thing.strip()}?")
    # Compare the two terms whose definitions are most alike (e.g. TCP and UDP).
    if len(gloss) >= 2 and library.vectorizer is not None:
        sims = cosine_similarity(library.vectorizer.transform([e["definition"] for e in gloss]))
        pairs = sorted(((sims[i, j], i, j) for i in range(len(gloss)) for j in range(i + 1, len(gloss))), reverse=True)
        for sim, i, j in pairs[:3]:
            if sim > 0.2:
                by_type["comparison"].append(
                    f"What is the difference between {nice(gloss[i]['term'])} and {nice(gloss[j]['term'])}?")
    for source in library.sources:
        if not source_ids or source["id"] in source_ids:
            title = re.sub(r"\.(pdf|txt|md)$", "", source["name"], flags=re.I)
            by_type["summary"].append(f"Summarize {title}.")

    # Take one question of each type in turn, keeping only ones the notes can answer.
    questions, i = [], 0
    while len(questions) < n and any(i < len(v) for v in by_type.values()):
        for kind in ["definition", "comparison", "list", "explanation", "summary"]:
            if i < len(by_type[kind]) and len(questions) < n:
                q = by_type[kind][i]
                hits = library.retrieve(q, source_ids, k=1)
                if (kind == "summary" or (hits and hits[0]["score"] >= 0.15)) and q not in questions:
                    questions.append(q)
        i += 1
    return questions


def study_guide(library, source_ids=None):
    chunks = library.selected_chunks(source_ids)
    sources = [s for s in library.sources if not source_ids or s["id"] in source_ids]
    return {
        "overview": [cite(s) for s in summarize(chunks, 4)],
        "key_terms": round_robin(glossary(chunks, limit=30))[:12],
        "sources": [{"id": s["id"], "name": s["name"], "number": s["number"], "kind": s["kind"],
                     "points": [cite(p) for p in central_sentences([c for c in chunks if c["source_id"] == s["id"]], 3)]}
                    for s in sources],
        "review": [library.ask(q, source_ids) for q in suggested_questions(library, source_ids, 4)],
    }


def make_quiz(library, source_ids=None, n=6, seed=None):
    rng = random.Random(seed)
    chunks = library.selected_chunks(source_ids)
    gloss = glossary(chunks, limit=40)
    # Candidate answers, remembering which source each one comes from.
    pool = {nice(e["term"]): e["source_id"] for e in gloss}

    pairs = [(e["term"], e) for e in gloss]  # definitions make the best questions
    rng.shuffle(pairs)
    quiz, used = [], set()
    for term, e in pairs:
        prompt = re.sub(rf"\b{re.escape(term)}\b", "_____", e["definition"], count=1, flags=re.I)
        if prompt == e["definition"] or term.lower() in used:
            continue
        answer = nice(term)
        wrong = [t for t in pool if not (set(t.lower().split()) & set(answer.lower().split()))]
        if len(wrong) < 3:
            continue
        # Prefer wrong options from the same source, so they are believable.
        wrong.sort(key=lambda t: (pool[t] != e["source_id"], rng.random()))
        options = wrong[:3] + [answer]
        rng.shuffle(options)
        quiz.append({"prompt": prompt, "options": options, "answer": options.index(answer),
                     "source_id": e["source_id"], "page": e["page"], "quote": e["definition"],
                     "passage": e["passage"]})
        used.add(term.lower())
        if len(quiz) == n:
            break
    return quiz
