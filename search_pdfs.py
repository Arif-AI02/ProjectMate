from pathlib import Path
import re, math
from collections import Counter
from pypdf import PdfReader

def keywords(text):
    return set(re.findall(r'\w+', text.lower())) - {'the','a','is','of','to','what','for','in','and','me','tell'}

from functools import lru_cache
import hashlib
def signature(folder):
    return tuple((str(p.resolve()),hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(Path(folder).glob("*.pdf")))

@lru_cache(maxsize=16)
def extracted(sig):
    pages=[]
    for filename,digest in sig:
        path=Path(filename)
        for i,page in enumerate(PdfReader(path).pages,1):
            text=page.extract_text() or ''
            if text.strip(): pages.append({'file':path.name,'page':i,'text':text})
    return pages

def search(folder, question, limit=5):
    pages=extracted(signature(folder))
    q=keywords(question)
    df=Counter(w for p in pages for w in keywords(p['text']))
    def score(p):
        words=Counter(re.findall(r'\w+',p['text'].lower()))
        return sum(math.log(1+(len(pages)-df[w]+.5)/(df[w]+.5))*words[w]/(words[w]+1) for w in q)
    return [p for p in sorted(pages,key=score,reverse=True)[:limit] if score(p)>0]
