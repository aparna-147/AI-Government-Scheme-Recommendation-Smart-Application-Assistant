from ..rag_pipeline import answer_from_official_sources

def respond(message: str, language: str):
    return answer_from_official_sources(message, language)
