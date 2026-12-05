"""Génération de QCM au format JSON, avec validation, mélange et sélection répartie."""
import json
import math
import random

from src.llm import ask_llm

SYSTEM = ("Tu es un enseignant qui rédige des QCM fidèles au texte fourni, en français. "
          "Tu réponds UNIQUEMENT avec du JSON valide, sans aucun texte autour.")

DIFFICULTES = {
    "facile": "Questions de rappel direct (définitions, faits) dont la réponse est écrite dans le texte.",
    "moyen": "Questions de compréhension : il faut reformuler ou relier deux idées du texte.",
    "difficile": "Questions d'application ou de comparaison, avec des mauvaises réponses très plausibles.",
}


def _parse_json(brut: str) -> list:
    debut, fin = brut.find("["), brut.rfind("]")
    if debut == -1 or fin == -1:
        raise ValueError("Pas de JSON dans la réponse")
    return json.loads(brut[debut:fin + 1])


def _valider(items: list) -> list[dict]:
    """Garde uniquement les questions bien formées (4 choix distincts)."""
    ok = []
    for it in items:
        try:
            question = str(it["question"]).strip()
            choix = [str(c).strip() for c in it["choix"]]
            if question and len(choix) == 4 and len(set(choix)) == 4:
                ok.append({"question": question, "choix": choix,
                           "explication": str(it.get("explication", "")).strip()})
        except (KeyError, TypeError):
            continue
    return ok


def generate_quiz(text: str, n: int = 3, difficulte: str = "moyen") -> list[dict]:
    """Génère n QCM à partir d'un texte. Retourne [] si le LLM échoue 3 fois."""
    prompt = f"""À partir du texte ci-dessous, rédige {n} QCM. {DIFFICULTES[difficulte]}
Format JSON strict (liste d'objets) :
[{{"question": "...", "choix": ["BONNE réponse", "mauvaise 1", "mauvaise 2", "mauvaise 3"], "explication": "..."}}]
Règles : la BONNE réponse est TOUJOURS le premier élément de "choix" (je mélangerai moi-même),
les 3 autres sont plausibles mais fausses, les choix n'ont pas de lettre (pas de "A)").

TEXTE :
{text[:6000]}"""
    items = []
    for _ in range(3):
        try:
            items = _valider(_parse_json(ask_llm(SYSTEM, prompt, temperature=0.4)))
            if items:
                break
        except ValueError:  # inclut json.JSONDecodeError
            continue

    for q in items:
        bonne = q["choix"][0]
        random.shuffle(q["choix"])
        q["bonne_index"] = q["choix"].index(bonne)
    return items


def generate_quiz_document(sections: list[dict], n: int = 5, difficulte: str = "moyen") -> list[dict]:
    """Quiz réparti sur tout le document : on choisit des sections espacées régulièrement."""
    nb_sections = min(len(sections), math.ceil(n / 2))
    pas = len(sections) / nb_sections
    choisies = [sections[int(i * pas)] for i in range(nb_sections)]
    par_section = math.ceil(n / nb_sections)

    quiz, vus = [], set()
    for s in choisies:
        for q in generate_quiz(s["text"], par_section, difficulte):
            if q["question"].lower() not in vus:  # évite les doublons
                vus.add(q["question"].lower())
                q["page"] = f"p.{s['page_start']}-{s['page_end']}"
                quiz.append(q)
    return quiz[:n]


if __name__ == "__main__":
    import sys
    from src.chunking import split_sections
    from src.ingestion import extract_pages

    chemin = sys.argv[1] if len(sys.argv) > 1 else "data/raw/cours.pdf"
    sections = split_sections(extract_pages(chemin))
    for q in generate_quiz_document(sections, n=3, difficulte="moyen"):
        print(f"\n{q['question']}  ({q['page']})")
        for i, c in enumerate(q["choix"]):
            print(f"  {'ABCD'[i]}) {c}" + ("   <-- bonne réponse" if i == q["bonne_index"] else ""))
        print("  Explication :", q["explication"])