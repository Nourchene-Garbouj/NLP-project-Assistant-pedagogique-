"""Chatbot RAG : recherche des passages, génération avec citations, refus hors périmètre."""
from src.indexing import embed_query, get_collection
from src.llm import ask_llm

# Distance cosinus au-delà de laquelle on considère la question hors cours.
# À CALIBRER avec `python -m src.chatbot` (voir la section Test).
SEUIL_DISTANCE = 0.20

SYSTEM = """Tu es un assistant pédagogique. Réponds UNIQUEMENT à partir des extraits de cours fournis.
Règles :
- Explique de façon claire, adaptée à un étudiant, dans la langue de la question.
- Cite tes sources après chaque affirmation au format [document, p.X].
- Si les extraits ne contiennent pas la réponse, dis-le clairement au lieu d'inventer.
- N'utilise aucune connaissance extérieure aux extraits."""

REFUS = "Cette information ne figure pas dans le cours sélectionné. Reformule ta question ou choisis un autre document."


def retrieve(question: str, k: int = 4, doc: str | None = None) -> list[dict]:
    """Retourne les k passages les plus proches (avec distance, document, page)."""
    requete = {"query_embeddings": embed_query(question), "n_results": k}
    if doc:
        requete["where"] = {"doc": doc}
    res = get_collection().query(**requete)
    return [
        {"text": d, "doc": m["doc"], "page": m["page"], "distance": dist}
        for d, m, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])
    ]


def answer(question: str, doc: str | None = None, k: int = 4, seuil: float = SEUIL_DISTANCE) -> dict:
    """Retourne {'answer', 'sources', 'in_scope'}."""
    passages = retrieve(question, k, doc)
    if not passages or passages[0]["distance"] > seuil:
        return {"answer": REFUS, "sources": passages, "in_scope": False}

    contexte = "\n\n".join(f"[{p['doc']}, p.{p['page']}]\n{p['text']}" for p in passages)
    reponse = ask_llm(SYSTEM, f"EXTRAITS :\n{contexte}\n\nQUESTION : {question}")
    return {"answer": reponse, "sources": passages, "in_scope": True}


if __name__ == "__main__":
    print("Mode test (Ctrl+C pour quitter). Affiche la distance pour calibrer le seuil.")
    while True:
        q = input("\nQuestion : ")
        res = answer(q)
        print(f"Meilleure distance : {res['sources'][0]['distance']:.3f} | dans le cours : {res['in_scope']}")
        print(res["answer"])