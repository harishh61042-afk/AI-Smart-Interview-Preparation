"""Shared text-processing helpers (tokenising, stemming, keyword ranking).

NLTK's PorterStemmer is used for stemming. It needs no downloaded corpora, so the
project works straight after `pip install`. If NLTK is somehow missing, a very small
suffix-stripping fallback keeps the application running.
"""
import re
from collections import Counter
from functools import lru_cache

try:  # pragma: no cover - exercised implicitly
    from nltk.stem import PorterStemmer

    _stemmer = PorterStemmer()

    def _stem_word(word):
        return _stemmer.stem(word)

except Exception:  # pragma: no cover - only when NLTK is not installed

    def _stem_word(word):
        for suffix in ("ingly", "edly", "ing", "ed", "es", "s", "ly"):
            if word.endswith(suffix) and len(word) - len(suffix) >= 3:
                return word[: -len(suffix)]
        return word


STOPWORDS = frozenset(
    """a about above after again against all also am an and any are as at be because been before
    being below between both but by can could did do does doing down during each few for from
    further had has have having he her here hers him his how i if in into is it its itself just
    me more most my no nor not now of off on once only or other our ours out over own same she
    should so some such than that the their theirs them then there these they this those through
    to too under until up very was we were what when where which while who whom why will with
    would you your yours yourself able etc via per within across including include includes
    using use used well""".split()
)

# Words that appear in almost every job description and say nothing about the role.
JD_FLUFF = frozenset(
    """experience years year work working role job position candidate candidates company team
    teams responsibilities responsibility requirements requirement required preferred plus
    ability strong good great excellent knowledge understanding skills skill looking seeking
    join opportunity employee employees will must should need needs needed least minimum
    qualification qualifications degree bachelor bachelors master masters equivalent
    benefits salary apply application including related relevant like etc new help helps
    build building develop developing development design designing ensure ensuring support
    business projects project environment ideal based best high level key various multiple
    successful excellent proven demonstrated hands-on hands handson familiarity familiar
    proficiency proficient working fast-paced fast paced day daily make making""".split()
)

_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9+#]*(?:[.\-][A-Za-z0-9+#]+)*")
_SENT_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")


def normalize_whitespace(text):
    """Collapse runs of spaces/tabs, keep paragraph structure, strip odd characters."""
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace(" ", " ")
    text = re.sub(r"[​‌‍﻿]", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def tokenize(text):
    return [t.rstrip(".-") for t in _TOKEN_RE.findall(text or "")]


@lru_cache(maxsize=50000)
def stem(word):
    return _stem_word(word.lower())


def content_words(text):
    """Lower-case non-stopword tokens of length >= 2."""
    out = []
    for tok in tokenize(text):
        low = tok.lower()
        if len(low) >= 2 and low not in STOPWORDS:
            out.append(low)
    return out


def stem_set(text):
    return {stem(w) for w in content_words(text)}


def stem_bigrams(text):
    words = [stem(w) for w in content_words(text)]
    return {(words[i], words[i + 1]) for i in range(len(words) - 1)}


def split_sentences(text):
    return [s.strip() for s in _SENT_SPLIT_RE.split(text or "") if s and s.strip()]


def top_terms(text, n=20, exclude_stems=frozenset()):
    """Rank candidate keywords (single words and two-word phrases) from a text.

    Ranking is by frequency, then by first appearance. Generic job-description words
    and anything in `exclude_stems` (e.g. already captured as skills) are skipped.
    """
    words = content_words(text)
    counts, first_seen, display = Counter(), {}, {}

    def usable(w):
        return (
            len(w) >= 3
            and w not in JD_FLUFF
            and not w.isdigit()
            and stem(w) not in exclude_stems
        )

    for i, w in enumerate(words):
        if usable(w):
            key = (stem(w),)
            counts[key] += 1
            first_seen.setdefault(key, i)
            display.setdefault(key, w)
        if i + 1 < len(words) and usable(w) and usable(words[i + 1]):
            key = (stem(w), stem(words[i + 1]))
            counts[key] += 1
            first_seen.setdefault(key, i)
            display.setdefault(key, f"{w} {words[i + 1]}")

    # Phrases need to repeat to be meaningful; single words only need one mention
    # when the text is short.
    ranked = []
    for key, c in counts.items():
        if len(key) == 2 and c < 2:
            continue
        ranked.append((-c, -len(key), first_seen[key], key))
    ranked.sort()

    chosen, covered = [], set()
    for _, _, _, key in ranked:
        if len(key) == 1 and key[0] in covered:
            continue
        chosen.append(key)
        covered.update(key)
        if len(chosen) >= n:
            break
    return [display[k] for k in chosen]


def term_in_resume(term, resume_stems, resume_bigrams):
    """True when every word of `term` (as a stem) occurs in the resume."""
    parts = [stem(w) for w in content_words(term)]
    if not parts:
        return False
    if len(parts) == 1:
        return parts[0] in resume_stems
    return all(p in resume_stems for p in parts) and (
        any((parts[i], parts[i + 1]) in resume_bigrams for i in range(len(parts) - 1))
    )


def redact_personal_data(text):
    """Remove e-mail addresses, phone numbers and URLs before text leaves the server."""
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[email]", text or "")
    text = re.sub(r"https?://\S+|www\.\S+", "[link]", text)
    text = re.sub(r"(?<!\d)(?:\+?\d[\d\s().-]{8,}\d)(?!\d)", "[phone]", text)
    return text
