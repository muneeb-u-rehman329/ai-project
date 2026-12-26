"""
STEP 1 - TEXT PREPROCESSING
===========================
Raw text from PDFs is messy: words broken across lines, extra spaces,
bullet symbols. Before any model can use it we clean it and cut it into
small pieces.

Functions in this file
  clean_text()          fix spacing and broken words from PDFs
  split_sentences()     cut a page into sentences
  tokenize()            lowercase -> keep letters/numbers -> remove stopwords -> stem
  normalize_question()  lighter cleaning used by the Naive Bayes question model
  make_chunks()         group sentences into small overlapping chunks (used by RAG)
"""

import re

from nltk.stem import PorterStemmer
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

# 318 common English words ("the", "is", "and") + question words that carry no topic.
QUESTION_WORDS = {
    "does", "did", "doing", "explain", "describe", "define", "tell", "compare", "vs", "versus",
    "please", "briefly", "work", "works", "working", "use", "used", "uses", "using", "useful",
    "purpose", "role", "important", "importance", "happen", "happens", "main", "different",
    "difference", "differences", "differ", "improve", "improves", "help", "helps", "need",
    "needs", "good", "better", "best", "calculate", "calculated", "type", "types", "kind",
    "kinds", "way", "ways", "example", "examples", "meaning", "mean", "meant",
}
STOPWORDS = set(ENGLISH_STOP_WORDS) | QUESTION_WORDS
stemmer = PorterStemmer()            # "networks" -> "network", "learning" -> "learn"

BULLET = re.compile(r"^\s*(?:[-*•●▪–]|\d+[.)])\s+")


def clean_text(text):
    """Fix the usual problems of text copied out of a PDF."""
    text = text.replace("­", "")                # invisible soft hyphens
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)      # "learn-\ning" -> "learning"
    text = re.sub(r"[ \t]+", " ", text)               # many spaces -> one space
    text = re.sub(r"\n\s*\n+", "\n\n", text)          # many blank lines -> one
    return text.strip()


def remove_repeated_lines(pages):
    """
    Remove headers/footers: a line that appears on at least half of the pages
    (ignoring page numbers) is not real content, e.g. "CS-101 notes  Page 3 of 6".
    """
    if len(pages) < 3:
        return pages
    pattern = lambda line: re.sub(r"\d+", "#", line.strip().lower())
    counts = {}
    for page in pages:
        for p in {pattern(line) for line in page.split("\n") if line.strip()}:
            counts[p] = counts.get(p, 0) + 1
    repeated = {p for p, n in counts.items() if n >= len(pages) / 2}
    return ["\n".join(line for line in page.split("\n") if pattern(line) not in repeated)
            for page in pages]


def split_sentences(text):
    """
    Split a page into sentences.
    Bullet points and headings become their own "sentence" so that a list
    in the notes is not glued into one long line.
    """
    sentences = []
    for paragraph in clean_text(text).split("\n\n"):
        # A line that starts with a bullet or "1." begins a new item.
        # A heading ("Model Evaluation") is always an item of its own.
        items, current = [], []
        for line in paragraph.split("\n"):
            line = line.strip()
            if not line:
                continue
            if (BULLET.match(line) or is_heading(line)) and current:
                items.append(" ".join(current))
                current = []
            current.append(BULLET.sub("", line))
            if is_heading(line):
                items.append(" ".join(current))
                current = []
        if current:
            items.append(" ".join(current))

        for item in items:
            # Split after . ! or ? when the next word starts with a capital or a digit.
            for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", item):
                sentence = sentence.strip()
                if len(sentence) > 2:
                    sentences.append(sentence)
    return sentences


def is_heading(line):
    """A short line with no end punctuation that starts with a capital or is mostly
    capitalised words, e.g. 'Model Evaluation' or 'k-Nearest Neighbours'."""
    words = line.split()
    capitalised = sum(bool(re.search(r"(^|-)[A-Z]", w)) for w in words)
    return (0 < len(words) <= 6 and not re.search(r"[.!?:;,]$", line.strip())
            and (line[:1].isupper() or capitalised >= len(words) / 2))


def tokenize(text):
    """
    Used for RETRIEVAL (TF-IDF + KNN).
    "The Neural Networks are learning!" -> ["neural", "network", "learn"]
    """
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [stemmer.stem(w) for w in words if w not in STOPWORDS and len(w) > 1]


def normalize_question(text):
    """
    Used for the NAIVE BAYES question-type model.
    We do NOT remove stopwords here: words like "what", "how", "why",
    "between" and "list" are stopwords, but they are exactly what tells us
    the type of question.
    """
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def word_count(text):
    return len(re.findall(r"\w+", text))


def make_chunks(sentences, max_words=80, overlap=1):
    """
    Group sentences into chunks of about `max_words` words.
    Neighbouring chunks share `overlap` sentence(s) so an idea that sits on
    a chunk border is not lost.
    Returns a list of chunks, each chunk is a list of sentences.
    """
    chunks, current, size = [], [], 0
    for sentence in sentences:
        current.append(sentence)
        size += word_count(sentence)
        if size >= max_words:
            chunks.append(current)
            current = current[-overlap:] if overlap else []
            size = sum(word_count(s) for s in current)
    # Keep the leftover sentences unless they are only the overlap we just copied.
    if current and (not chunks or current != chunks[-1][-overlap:]):
        chunks.append(current)
    return chunks
