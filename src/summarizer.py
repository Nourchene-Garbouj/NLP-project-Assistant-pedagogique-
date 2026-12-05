"""Résumés à 3 niveaux (court / moyen / détaillé) par map-reduce, avec cache disque."""
import json
from pathlib import Path

from src.llm import ask_llm

CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"

SYSTEM = ("Tu résumes des documents de cours en français. Reste fidèle au texte : "
          "n'ajoute aucune information absente du document et n'invente rien.")

NIVEAUX = {
    "court": "Rédige un résumé court de 3 à 5 phrases : uniquement les idées essentielles.",
    "moyen": "Rédige un résumé d'environ 150 à 250 mots qui suit la structure du cours.",
    "detaille": ("Rédige un résumé structuré (400 à 600 mots) avec des titres, "
                 "les définitions importantes et les points clés en listes à puces."),
}


def summarize_section(text: str) -> str:
    """MAP : résume une section en 80 à 120 mots."""
    return ask_llm(SYSTEM, f"Résume ce passage de cours en 80 à 120 mots :\n\n{text}")


def get_partial_summaries(doc_name: str, sections: list[dict], progress=None) -> list[str]:
    """Résumés partiels de toutes les sections (sauvegardés : on ne paie l'appel qu'une fois).
    Pour forcer un recalcul, supprime le fichier data/processed/<doc>_partials.json."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    fichier = CACHE_DIR / f"{doc_name}_partials.json"
    if fichier.exists():
        return json.loads(fichier.read_text(encoding="utf-8"))

    parties = []
    for i, s in enumerate(sections):
        parties.append(summarize_section(s["text"]))
        if progress:
            progress(i + 1, len(sections))
    fichier.write_text(json.dumps(parties, ensure_ascii=False, indent=2), encoding="utf-8")
    return parties


def _reduce_batches(parties: list[str], taille_lot: int = 8) -> list[str]:
    """Si trop de résumés partiels, on les fusionne par lots avant le résumé final."""
    while len(parties) > taille_lot:
        parties = [
            ask_llm(SYSTEM, "Fusionne ces résumés en un seul résumé d'environ 150 mots :\n\n"
                    + "\n\n".join(parties[i:i + taille_lot]))
            for i in range(0, len(parties), taille_lot)
        ]
    return parties


def final_summary(partiels: list[str], niveau: str = "moyen") -> str:
    """REDUCE : résumé final au niveau demandé."""
    parties = _reduce_batches(list(partiels))
    texte = "\n\n".join(f"- {p}" for p in parties)
    return ask_llm(SYSTEM, f"{NIVEAUX[niveau]}\n\nRésumés partiels du document, dans l'ordre :\n{texte}")


if __name__ == "__main__":
    import sys
    from src.chunking import split_sections
    from src.ingestion import extract_pages

    chemin = sys.argv[1] if len(sys.argv) > 1 else "data/raw/cours.pdf"
    nom = Path(chemin).stem
    sections = split_sections(extract_pages(chemin))
    print(f"{len(sections)} sections à résumer (patience)...")
    partiels = get_partial_summaries(nom, sections, progress=lambda i, n: print(f"  section {i}/{n}"))
    for niveau in ["court", "moyen", "detaille"]:
        print(f"\n===== {niveau.upper()} =====\n{final_summary(partiels, niveau)}")