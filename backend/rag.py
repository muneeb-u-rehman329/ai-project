"""
STEP 3 - RETRIEVAL-AUGMENTED GENERATION (RAG)
=============================================
R  Retrieval   TF-IDF turns every chunk of the notes into a vector.
               k-Nearest Neighbours (cosine distance) finds the 4 chunks
               closest to the question.
A  Augmented   Only those retrieved chunks may be used for the answer.
G  Generation  Extractive: we copy sentences out of the retrieved chunks.
               The Naive Bayes question type decides the shape:
                 definition   best sentence + the next one
                 explanation  best sentence + the next two (reads like a paragraph)
                 list         the list in the notes ("The steps are:" + its items)
                 comparison   a short definition of each of the two things
                 summary      the most central sentences (see study_tools.summarize)
               Every sentence keeps a citation to its source and page.

Grounding check (no made-up answers): one page of the notes must contain the
question's keywords (one may be missing if there are 4 or more), and the best
chunk must be similar enough. Otherwise we say the notes don't cover it.
"""

import io
import json
import re
import time
import uuid
from pathlib import Path

import joblib
import numpy as np
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.neighbors import NearestNeighbors

import study_tools
from preprocessing import (clean_text, is_heading, make_chunks, normalize_question,
                           remove_repeated_lines, split_sentences, tokenize, word_count)

TOP_K = 4               # how many chunks KNN returns
MIN_SIMILARITY = 0.08   # below this, the notes don't really cover the question
NOT_FOUND = ("I couldn't find this in your notes. Try other words, "
             "or add a source that covers it.")
READ_ON = {"definition": 1, "explanation": 2}   # sentences taken after the best one
DEFINES = re.compile(r"\b((is|are) (a|an|the|one|when|used|called|defined|known|very)|"
                     r"refers to|means|stands for|happens when|occurs when)\b", re.I)
SUMMARY_WORDS = set(tokenize(
    "summarize summarise summary overview recap outline gist key main points ideas "
    "takeaways highlights notes lecture document chapter section reading material "
    "sources pdf topic everything brief briefly short quick big picture cover covered "
    "important essential core revision tl dr sum talk week article report lesson"))
COMPARE_PATTERNS = [
    r"differences? between (.+?) and (.+)",
    r"distinguish between (.+?) and (.+)",
    r"compare (.+?) (?:and|with|to|vs\.?|versus) (.+)",
    r"contrast (.+?) (?:and|with) (.+)",
    r"how (?:is|are|does|do) (.+?) differ(?:ent)? from (.+)",
    r"how (?:do|does) (.+?) and (.+?) differ",
    r"is (.+?) the same as (.+)",
    r"(.+?) (?:vs\.?|versus) (.+)",
]


def read_pages(filename, data):
    """Text of each page. PDFs keep their real pages; text files are cut into ~250-word parts."""
    if filename.lower().endswith(".pdf"):
        pages = [page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages]
        return remove_repeated_lines(pages)

    text = data.decode("utf-8", errors="ignore")
    if filename.lower().endswith(".md"):  # drop Markdown symbols: # headings, **bold**, `code`
        text = re.sub(r"^#+\s*", "", text, flags=re.M)
        text = re.sub(r"[*_`]{1,3}", "", text)
    if "\f" in text:  # form feed = explicit page break
        return text.split("\f")
    pages, current = [], []
    for paragraph in re.split(r"\n\s*\n", text):
        current.append(paragraph)
        if word_count("\n\n".join(current)) >= 250:
            pages.append("\n\n".join(current))
            current = []
    if current:
        pages.append("\n\n".join(current))
    return pages


def comparison_terms(question):
    """'Compare bagging and boosting' -> ['bagging', 'boosting']"""
    q = question.lower().strip().rstrip("?.! ")
    for pattern in COMPARE_PATTERNS:
        match = re.search(pattern, q)
        if match:
            terms = [re.sub(r"^(the|a|an)\s+", "", t.strip(" ,")) for t in match.groups()]
            if all(terms):
                return terms
    return None


class NotesLibrary:
    """Holds the uploaded notes, the TF-IDF + KNN index and the question model."""

    def __init__(self, storage_file, model_file):
        self.storage_file = Path(storage_file)
        self.question_model = joblib.load(model_file)
        self.sources, self.chunks, self.pages = [], [], {}
        self.vectorizer = self.matrix = self.knn = None
        if self.storage_file.exists():
            saved = json.loads(self.storage_file.read_text())
            self.sources, self.chunks, self.pages = saved["sources"], saved["chunks"], saved["pages"]
        self._build_index()

    # ------------------------------------------------------------ sources
    def add_source(self, filename, data):
        pages = read_pages(filename, data)
        source_id = uuid.uuid4().hex[:8]
        number = max((s["number"] for s in self.sources), default=0) + 1
        new_chunks = []
        for page_number, page_text in enumerate(pages, start=1):
            for sentences in make_chunks(split_sentences(page_text)):
                new_chunks.append({
                    "id": f"{source_id}-{len(new_chunks)}",
                    "order": len(new_chunks),
                    "source_id": source_id,
                    "page": page_number,
                    "sentences": sentences,
                    "text": " ".join(sentences),
                })
        if not new_chunks:
            raise ValueError("No readable text found. Scanned PDFs (pictures of pages) are not supported.")

        self.sources.append({
            "id": source_id,
            "number": number,
            "name": filename,
            "kind": "pdf" if filename.lower().endswith(".pdf") else "text",
            "pages": len(pages),
            "chunks": len(new_chunks),
            "words": sum(word_count(p) for p in pages),
            "added": time.time(),
        })
        self.chunks.extend(new_chunks)
        self.pages[source_id] = [clean_text(p) for p in pages]
        self._build_index()
        self._save()
        return self.sources[-1]

    def remove_source(self, source_id):
        self.sources = [s for s in self.sources if s["id"] != source_id]
        self.chunks = [c for c in self.chunks if c["source_id"] != source_id]
        self.pages.pop(source_id, None)
        self._build_index()
        self._save()

    def source(self, source_id):
        return next((s for s in self.sources if s["id"] == source_id), None)

    def page_sentences(self, source_id, page_number):
        return split_sentences(self.pages[source_id][page_number - 1])

    def page(self, source_id, page_number):
        """One page split into sentences, for the source reader."""
        return [{"text": s, "heading": is_heading(s)} for s in self.page_sentences(source_id, page_number)]

    def selected_chunks(self, source_ids=None):
        return [c for c in self.chunks if not source_ids or c["source_id"] in source_ids]

    # ------------------------------------------------------------ index (TF-IDF + KNN)
    def _build_index(self):
        self._page_words = {}  # cache for the grounding check
        if not self.chunks:
            self.vectorizer = self.matrix = self.knn = None
            return
        self.vectorizer = TfidfVectorizer(tokenizer=tokenize, token_pattern=None, lowercase=False,
                                          ngram_range=(1, 2), sublinear_tf=True)
        self.matrix = self.vectorizer.fit_transform([c["text"] for c in self.chunks])
        self.knn = NearestNeighbors(metric="cosine", algorithm="brute").fit(self.matrix)

    def retrieve(self, query, source_ids=None, k=TOP_K):
        """KNN search: the k chunks whose TF-IDF vectors point the same way as the question's."""
        if self.knn is None:
            return []
        query_vector = self.vectorizer.transform([query])
        if query_vector.nnz == 0:  # none of the question's words appear anywhere in the notes
            return []
        distances, indices = self.knn.kneighbors(query_vector, n_neighbors=len(self.chunks))
        hits = []
        for distance, index in zip(distances[0], indices[0]):
            chunk = self.chunks[index]
            if source_ids and chunk["source_id"] not in source_ids:
                continue
            hits.append({"chunk": chunk, "score": round(1 - float(distance), 3)})  # similarity = 1 - distance
            if len(hits) == k:
                break
        return hits

    # ------------------------------------------------------------ grounding check
    def page_words(self, chunk):
        key = (chunk["source_id"], chunk["page"])
        if key not in self._page_words:
            self._page_words[key] = set(tokenize(self.pages[chunk["source_id"]][chunk["page"] - 1]))
        return self._page_words[key]

    def missing_keywords(self, keywords, chunk):
        """Keywords of the question that are NOT on the chunk's page."""
        return keywords - self.page_words(chunk)

    def grounded_hits(self, keywords, hits):
        """Keep only retrieved chunks whose page contains the keywords (1 may be missing if there are 4+)."""
        allowed = 1 if len(keywords) >= 4 else 0
        return [h for h in hits if h["score"] >= MIN_SIMILARITY and keywords
                and len(self.missing_keywords(keywords, h["chunk"])) <= allowed]

    # ------------------------------------------------------------ question type (Naive Bayes)
    def classify(self, question):
        probabilities = self.question_model.predict_proba([normalize_question(question)])[0]
        labels = self.question_model.classes_
        best = int(np.argmax(probabilities))
        ranked = sorted(zip(labels, probabilities), key=lambda pair: -pair[1])
        return labels[best], float(probabilities[best]), [
            {"type": label, "probability": round(float(p), 3)} for label, p in ranked]

    # ------------------------------------------------------------ answer (extractive generation)
    def ask(self, question, source_ids=None):
        question_type, confidence, probabilities = self.classify(question)
        hits = self.retrieve(question, source_ids)
        keywords = set(tokenize(question))
        working = {
            "keywords": list(dict.fromkeys(tokenize(question))),
            "missing": sorted(self.missing_keywords(keywords, hits[0]["chunk"])) if hits else sorted(keywords),
            "question_type": question_type,
            "confidence": round(confidence, 3),
            "probabilities": probabilities,
            "retrieved": [self._hit_info(h) for h in hits],
            "threshold": MIN_SIMILARITY,
        }

        # "Summarize the notes" has no topic words -> summarise everything that is selected.
        # "Summarize decision trees" has a topic -> summarise only the pages about it.
        if question_type == "summary":
            topic = keywords - SUMMARY_WORDS
            if not topic:
                pool = self.selected_chunks(source_ids)
            else:
                pool = [h["chunk"] for h in self.grounded_hits(topic, hits)]
                working["missing"] = sorted(topic - self.page_words(hits[0]["chunk"])) if hits else sorted(topic)
            picked = study_tools.summarize(pool, 5) if pool else []
            return self._compose(question, "bullets", [{"heading": None, "sentences": picked}], working)

        # Each side of a comparison is checked on its own: one side can be missing from the notes.
        if question_type == "comparison" and (terms := comparison_terms(question)):
            blocks = []
            for term, other in [(terms[0], terms[1]), (terms[1], terms[0])]:
                term_hits = self.grounded_hits(set(tokenize(term)), self.retrieve(term, source_ids, k=3))
                blocks.append({"heading": term, "sentences":
                               self.best_sentences(term, term_hits, 2, prefer_definitions=True, avoid=other)})
            return self._compose(question, "comparison", blocks, working)

        hits = self.grounded_hits(keywords, hits)  # only pages that really talk about the question
        if not hits:
            return self._compose(question, "paragraph", [], working)

        if question_type == "list":
            items = self.find_list(question, hits)
            if items:
                return self._compose(question, "bullets", [{"heading": None, "sentences": items}], working)
            picked = self.best_sentences(question, hits, 4)
            return self._compose(question, "bullets", [{"heading": None, "sentences": picked}], working)

        # definition / explanation (and comparisons we could not split): best sentence, then read on.
        best = self.best_sentences(question, hits, 1, prefer_definitions=True)  # start from "X is ..." if there is one
        if best and question_type == "definition" and not self.mentions_keywords(best[0]["text"], question):
            best = []  # stricter for definitions: the defining sentence itself must contain the keywords
        sentences = self.read_on(best[0], READ_ON.get(question_type, 2), question) if best else []
        return self._compose(question, "paragraph", [{"heading": None, "sentences": sentences}], working)

    @staticmethod
    def mentions_keywords(sentence, question):
        """The sentence contains the question's keywords (one may be missing if there are 3 or more)."""
        keywords = set(tokenize(question))
        allowed_missing = 1 if len(keywords) >= 3 else 0
        return len(keywords - set(tokenize(sentence))) <= allowed_missing

    @staticmethod
    def defines_subject(sentence):
        """'Naive Bayes is a classifier' -> {'naiv', 'bay'} (the words before 'is'); None if not a definition."""
        match = DEFINES.search(sentence)
        return set(tokenize(sentence[:match.start()])) if match else None

    def best_sentences(self, query, hits, n, prefer_definitions=False, avoid=None):
        """Score every sentence of the retrieved chunks against the query and keep the best n.
        `avoid`: in a comparison, the *other* thing being compared."""
        candidates, seen = [], set()
        for hit in hits:
            for sentence in hit["chunk"]["sentences"]:
                if sentence.lower() in seen or word_count(sentence) < 5 or is_heading(sentence):
                    continue  # skip duplicates (chunks overlap), headings and fragments
                seen.add(sentence.lower())
                candidates.append({"text": sentence, "chunk": hit["chunk"], "chunk_score": hit["score"]})
        if avoid:  # in a comparison: keep sentences about this thing and not about the other thing
            this, other = set(tokenize(query)), set(tokenize(avoid))
            candidates = [c for c in candidates if this <= set(tokenize(c["text"]))
                          and not other <= set(tokenize(c["text"]))] or candidates
        if not candidates:
            return []
        query_words = set(tokenize(query))
        similarity = cosine_similarity(self.vectorizer.transform([query]),
                                       self.vectorizer.transform([c["text"] for c in candidates]))[0]
        for candidate, sim in zip(candidates, similarity):
            candidate["score"] = sim + 0.3 * candidate["chunk_score"]       # bonus: in a highly ranked chunk
            subject = self.defines_subject(candidate["text"])
            if prefer_definitions and subject:                              # bonus: "Overfitting is ..." sentence,
                candidate["score"] += 0.3 * len(subject & query_words) / len(subject)  # bigger if it is about the question
        ranked = sorted(candidates, key=lambda c: -c["score"])
        return [c for c in ranked if c["score"] > 0.05][:n]

    def read_on(self, anchor, extra, question=None):
        """The anchor sentence plus the next `extra` sentences on the same page.
        Stops at a heading, or (when a question is given) when the notes start defining something else."""
        chunk = anchor["chunk"]
        page = self.page_sentences(chunk["source_id"], chunk["page"])
        if anchor["text"] not in page:
            return [anchor]
        out = [anchor]
        for sentence in page[page.index(anchor["text"]) + 1:]:
            subject = self.defines_subject(sentence)
            new_term = question and subject and len(subject) <= 4 and not subject & set(tokenize(question))
            if len(out) > extra or is_heading(sentence) or new_term:
                break
            out.append({"text": sentence, "chunk": self._chunk_with(chunk, sentence)})
        return out

    def find_list(self, question, hits):
        """If the notes introduce a list ('The main steps are:'), return that list."""
        for hit in hits[:2]:
            for sentence in hit["chunk"]["sentences"]:
                if ":" in sentence and set(tokenize(sentence)) & set(tokenize(question)):
                    items = self.read_on({"text": sentence, "chunk": hit["chunk"]}, 6)
                    if len(items) >= 3:
                        return items
        return None

    def _chunk_with(self, near, sentence):
        """The chunk (same source and page) that contains this sentence - needed for its citation."""
        for c in self.chunks:
            if c["source_id"] == near["source_id"] and c["page"] == near["page"] and sentence in c["sentences"]:
                return c
        return near

    def _compose(self, question, answer_format, blocks, working):
        """Number the citations (one number per chunk) and build the JSON the UI renders."""
        citations, number_of, out_blocks = [], {}, []
        for block in blocks:
            sentences = []
            for s in block["sentences"]:
                chunk = s["chunk"]
                if chunk["id"] not in number_of:
                    number_of[chunk["id"]] = len(citations) + 1
                    citations.append({**self._chunk_info(chunk), "n": number_of[chunk["id"]],
                                      "quotes": [], "subject": None})
                citation = citations[number_of[chunk["id"]] - 1]
                citation["quotes"].append(s["text"])
                citation["subject"] = citation["subject"] or self._heading_before(chunk, s["text"])
                sentences.append({"text": s["text"], "cite": citation["n"]})
            out_blocks.append({"heading": block["heading"], "sentences": sentences})
        grounded = any(b["sentences"] for b in out_blocks)  # comparison: at least one side found
        if not grounded:  # honest refusal instead of a made-up answer
            out_blocks = [{"heading": None, "sentences": [{"text": NOT_FOUND, "cite": None}]}]
        return {"question": question, "grounded": grounded, "format": answer_format,
                "blocks": out_blocks, "citations": citations, "working": working}

    # ------------------------------------------------------------ helpers
    def _chunk_info(self, chunk):
        source = self.source(chunk["source_id"])
        passage = " ".join(s for s in chunk["sentences"] if not is_heading(s))  # headings are shown separately
        return {"source_id": chunk["source_id"], "source": source["name"], "number": source["number"],
                "kind": source["kind"], "page": chunk["page"], "passage": passage}

    def _hit_info(self, hit):
        info = self._chunk_info(hit["chunk"])
        return {**info, "score": hit["score"], "passage": info["passage"][:180]}

    def _heading_before(self, chunk, sentence):
        """The last heading above this sentence (this page or earlier) - the subject on the citation card."""
        heading = None
        for page_number in range(1, chunk["page"] + 1):
            for s in self.page_sentences(chunk["source_id"], page_number):
                if page_number == chunk["page"] and s == sentence:
                    return heading
                if is_heading(s):
                    heading = s
        return heading

    def _save(self):
        self.storage_file.parent.mkdir(exist_ok=True)
        self.storage_file.write_text(json.dumps(
            {"sources": self.sources, "chunks": self.chunks, "pages": self.pages}))
