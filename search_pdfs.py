# Finds relevant pages in project PDF documents.
# Ranks pages using words from the user question.

import hashlib
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from pypdf import PdfReader


def keywords(text):
    # Ignore common words that do not help the search.
    common = {'the', 'a', 'is', 'of', 'to', 'what', 'for', 'in', 'and', 'me', 'tell'}
    words = set(re.findall(r'\w+', text.lower()))
    return words - common


def signature(folder):
    # Use file fingerprints to notice when a PDF has changed.
    files = []
    for path in sorted(Path(folder).glob('*.pdf')):
        fingerprint = hashlib.sha256(path.read_bytes()).hexdigest()
        files.append((str(path.resolve()), fingerprint))
    return tuple(files)


@lru_cache(maxsize=16)
def extracted(sig):
    # Cache the extracted text so repeated questions are faster.
    pages = []
    for filename, fingerprint in sig:
        path = Path(filename)
        reader = PdfReader(path)
        for number, page in enumerate(reader.pages, 1):
            text = page.extract_text() or ''
            if text.strip():
                pages.append({'file': path.name, 'page': number, 'text': text})
    return pages


def search(folder, question, limit=5):
    # Count how many pages contain each keyword.
    pages = extracted(signature(folder))
    question_words = keywords(question)
    document_frequency = Counter()
    for page in pages:
        document_frequency.update(keywords(page['text']))

    def score(page):
        # Give more weight to uncommon words and repeated matches.
        words = Counter(re.findall(r'\w+', page['text'].lower()))
        total = 0
        for word in question_words:
            frequency = document_frequency[word]
            weight = math.log(1 + (len(pages) - frequency + 0.5) / (frequency + 0.5))
            total += weight * words[word] / (words[word] + 1)
        return total

    ranked = sorted(pages, key=score, reverse=True)
    matches = []
    for page in ranked[:limit]:
        if score(page) > 0:
            matches.append(page)
    return matches
