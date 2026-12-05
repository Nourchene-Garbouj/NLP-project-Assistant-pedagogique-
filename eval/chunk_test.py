"""Compare plusieurs tailles de chunk : temps d'indexation et bon passage retrouvé (k=2)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.chatbot import retrieve  # noqa: E402
from src.chunking import chunk_pages  # noqa: E402
from src.indexing import get_collection, index_document  # noqa: E402
from src.ingestion import extract_pages  # noqa: E402

QUESTIONS = [
    ("Où s'est tenu le Sommet mondial de la société de l'information ?", "tunis"),
    ("Comment l'INSEE définit-elle l'économie numérique ?", "insee"),
    ("Quelle est la définition de l'OCDE ?", "ocde"),
    ("Comment l'ACSEL décrit-elle l'économie numérique ?", "acsel"),
    ("Qu'est-ce que la bulle Internet ?", "bulle"),
    ("Qu'est-ce que la Nouvelle Économie ?", "nouvelle"),
    ("Combien de transactions en ligne en 2017 ?", "transactions"),
    ("Quelle valeur de ventes à distance en 2017 ?", "ventes"),
    ("Qui sont les producteurs et les utilisateurs de TIC ?", "utilisateurs"),
    ("Qu'est-ce que l'économie de l'information et du savoir ?", "savoir"),
]
chemin = sys.argv[1] if len(sys.argv) > 1 else "data/raw/Cours_ECO.pdf"
nom = Path(chemin).stem
pages = extract_pages(chemin)
print("taille | chevauchement | chunks | temps (s) | bon passage")
for size, overlap in [(100, 20), (200, 40), (400, 80)]:
    doc = f"{nom}_c{size}"
    chunks = chunk_pages(pages, doc, size, overlap)
    duree = index_document(doc, chunks)
    ok = sum(any(mot in p["text"].lower() for p in retrieve(q, k=2, doc=doc)) for q, mot in QUESTIONS)
    print(f"{size} | {overlap} | {len(chunks)} | {duree:.1f} | {ok}/{len(QUESTIONS)}")
    get_collection().delete(where={"doc": doc})