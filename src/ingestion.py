"""Extraction et nettoyage du texte d'un PDF de cours."""
import re
import sys
from collections import Counter

import fitz  # PyMuPDF


def clean_page_text(text: str) -> str:
    """Nettoyage basique d'une page."""
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # mots coupés en fin de ligne
    text = re.sub(r"[ \t]+", " ", text)           # espaces multiples
    text = re.sub(r"\n{3,}", "\n\n", text)        # trop de sauts de ligne
    return text.strip()


def remove_headers_footers(pages: list[dict]) -> list[dict]:
    """Supprime les lignes qui se répètent sur beaucoup de pages (en-têtes/pieds de page)
    et les lignes qui ne contiennent qu'un numéro."""
    if len(pages) >= 4:
        compteur = Counter()
        for p in pages:
            compteur.update({l.strip() for l in p["text"].split("\n") if l.strip()})
        seuil = max(3, int(0.4 * len(pages)))
        repetees = {l for l, c in compteur.items() if c >= seuil and len(l) < 100}
    else:
        repetees = set()

    for p in pages:
        lignes = [
            l for l in p["text"].split("\n")
            if l.strip() not in repetees and not re.fullmatch(r"\s*\d+\s*", l)
        ]
        p["text"] = "\n".join(lignes).strip()
    return [p for p in pages if p["text"]]


def extract_pages(pdf_path: str) -> list[dict]:
    """Retourne une liste [{'page': 1, 'text': '...'}, ...] (numéros de page conservés)."""
    pages = []
    with fitz.open(pdf_path) as doc:
        for i, page in enumerate(doc, start=1):
            texte = clean_page_text(page.get_text())
            if texte:
                pages.append({"page": i, "text": texte})
    pages = remove_headers_footers(pages)

    total_mots = sum(len(p["text"].split()) for p in pages)
    if total_mots < 50:
        raise ValueError("Presque aucun texte extrait : le PDF est peut-être scanné (images).")
    return pages


if __name__ == "__main__":
    chemin = sys.argv[1] if len(sys.argv) > 1 else "data/raw/cours.pdf"
    pages = extract_pages(chemin)
    print(f"{len(pages)} pages extraites, {sum(len(p['text'].split()) for p in pages)} mots")
    milieu = pages[min(2, len(pages) - 1)]
    print(f"\n--- Page {milieu['page']} (500 premiers caractères) ---")
    print(milieu["text"][:500])