"""Découpage du texte : sections (résumés/quiz) et chunks (RAG)."""
import sys

from src.ingestion import extract_pages


def split_sections(pages: list[dict], words_per_section: int = 1000) -> list[dict]:
    """Regroupe des pages consécutives en grandes sections d'environ N mots."""
    sections, textes, nb_mots, debut = [], [], 0, None
    for p in pages:
        if debut is None:
            debut = p["page"]
        textes.append(p["text"])
        nb_mots += len(p["text"].split())
        fin = p["page"]
        if nb_mots >= words_per_section:
            sections.append({"text": "\n\n".join(textes), "page_start": debut, "page_end": fin})
            textes, nb_mots, debut = [], 0, None

    if textes:  # reste : on le fusionne s'il est trop petit
        reste = {"text": "\n\n".join(textes), "page_start": debut, "page_end": pages[-1]["page"]}
        if nb_mots < 200 and sections:
            sections[-1]["text"] += "\n\n" + reste["text"]
            sections[-1]["page_end"] = reste["page_end"]
        else:
            sections.append(reste)

    for i, s in enumerate(sections):
        s["id"] = i
    return sections


def chunk_pages(pages: list[dict], doc_name: str, size: int = 200, overlap: int = 40) -> list[dict]:
    """Découpe en chunks de `size` mots avec `overlap` mots de chevauchement.
    Chaque chunk garde la page de son premier mot (pour citer les sources).
    NB : le modèle e5 lit au maximum 512 tokens, d'où une taille de ~200 mots."""
    mots = [(w, p["page"]) for p in pages for w in p["text"].split()]
    chunks, pas = [], size - overlap
    for i, debut in enumerate(range(0, len(mots), pas)):
        bloc = mots[debut:debut + size]
        chunks.append({
            "id": f"{doc_name}-{i}",
            "doc": doc_name,
            "text": " ".join(w for w, _ in bloc),
            "page": bloc[0][1],
            "page_end": bloc[-1][1],
        })
        if debut + size >= len(mots):
            break
    return chunks


if __name__ == "__main__":
    chemin = sys.argv[1] if len(sys.argv) > 1 else "data/raw/cours.pdf"
    pages = extract_pages(chemin)
    sections = split_sections(pages)
    chunks = chunk_pages(pages, "cours")
    print(f"{len(sections)} sections, {len(chunks)} chunks")
    print("\nSection 0 :", sections[0]["page_start"], "->", sections[0]["page_end"], "|",
          len(sections[0]["text"].split()), "mots")
    print("\nChunk 0 :", chunks[0]["text"][:300], "...")