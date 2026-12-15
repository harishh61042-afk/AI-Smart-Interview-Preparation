"""Small NLP helpers shared by the services (tokenising, stemming, stop-words).

NLTK is used for tokenising/stemming. Only NLTK components that need NO extra data
download (regexp tokenizer, Porter stemmer) are used so the project runs offline.
"""
import re
from functools import lru_cache

_TOKEN_PATTERN = r"[A-Za-z][A-Za-z0-9+#.]*[A-Za-z0-9+#]|[A-Za-z]"


def _fallback_stem(word):
    return re.sub(r"(ing|ed|es|s)$", "", word) if len(word) > 4 else word


@lru_cache(maxsize=1)
def _nlp_functions():
    try:
        from nltk.stem import PorterStemmer
        from nltk.tokenize import RegexpTokenizer

        return RegexpTokenizer(_TOKEN_PATTERN).tokenize, PorterStemmer().stem
    except Exception:  # NLTK missing: fall back to a tiny regex implementation
        return re.compile(_TOKEN_PATTERN).findall, _fallback_stem

STOPWORDS = set(
    """
a about above after again against all also am an and any are as at be because been before being below between both but by
can could did do does doing down during each few for from further had has have having he her here hers him his how i if in
into is it its itself just me more most my myself no nor not now of off on once only or other our ours out over own same she
should so some such than that the their theirs them then there these they this those through to too under until up very was
we were what when where which while who whom why will with would you your yours etc eg ie via per within across using use
used including include includes ability able strong good excellent required requirements preferred plus must work working
experience experienced years year role team teams company candidate looking join responsibilities responsible knowledge
skills skill understanding familiar familiarity proficiency proficient hands-on hands strongly well new like need needs
""".split()
)

# Words that appear in nearly every job description and carry no signal.
GENERIC_JD_WORDS = set(
    """
job description position opportunity position benefits salary location apply applicants applicant seeking ideal
qualification qualifications degree bachelor master equivalent related field minimum least preferred responsibilities
duties develop developing development build building design designing ensure support supporting collaborate
collaborating deliver delivering drive driving manage managing business customers customer solutions solution
environment fast paced dynamic passionate motivated opportunity employer equal range various multiple
""".split()
)


def normalize_text(text):
    """Clean extracted text: bullets, odd whitespace and blank-line runs."""
    if not text:
        return ""
    text = text.replace("\x00", " ").replace("\r", "\n")
    text = re.sub("[•●▪‣◦⁃∙•●▪■◦]", "•", text)
    text = re.sub(r"[^\S\n]+", " ", text)
    text = re.sub(r"\n\s*\n\s*\n+", "\n\n", text)
    return "\n".join(line.strip() for line in text.split("\n")).strip()


def tokens(text):
    tokenize, _ = _nlp_functions()
    return [t.lower() for t in tokenize(text or "")]


def stem(word):
    _, stem_word = _nlp_functions()
    return stem_word(word.lower())


def content_stems(text, drop_generic=False):
    """Stemmed content words (stop-words removed)."""
    out = []
    for t in tokens(text):
        if t in STOPWORDS or len(t) < 2 or (drop_generic and t in GENERIC_JD_WORDS):
            continue
        out.append(stem(t))
    return out


def content_words(text, drop_generic=False):
    """Lower-cased content words (stop-words removed)."""
    return [t for t in tokens(text)
            if t not in STOPWORDS and len(t) > 2 and not (drop_generic and t in GENERIC_JD_WORDS)]


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+|\n+", text or "")
    return [p.strip() for p in parts if p and p.strip()]
