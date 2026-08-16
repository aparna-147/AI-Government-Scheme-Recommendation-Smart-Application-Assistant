"""Small local source index used when no external LLM is configured."""
_sources = []
def index_official_source(text, url, metadata=None):
    _sources.append({"text": text or "", "url": url, "metadata": metadata or {}})
def retrieve_answer(query, limit=3):
    words = {word.casefold() for word in query.split() if len(word) > 2}
    ranked = sorted(_sources, key=lambda item: sum(word in item["text"].casefold() for word in words), reverse=True)
    return ranked[:limit]
def summarize(text, limit=600): return (text or "").strip()[:limit]
def answer_from_official_sources(query, language="en"):
    results = retrieve_answer(query, 1)
    if not results: return {"answer": "No official source has been indexed yet.", "sources": []}
    source = results[0]
    return {"answer": summarize(source["text"]), "sources": [source["url"]], "language": language}
