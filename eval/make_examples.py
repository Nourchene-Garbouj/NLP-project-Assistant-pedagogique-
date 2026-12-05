"""Génère des exemples de résumés et de quiz dans eval/exemples.md (pour le rapport)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.chunking import split_sections  # noqa: E402
from src.ingestion import extract_pages  # noqa: E402
from src.quiz import generate_quiz_document  # noqa: E402
from src.summarizer import final_summary, get_partial_summaries  # noqa: E402

chemin = sys.argv[1] if len(sys.argv) > 1 else "data/raw/cours.pdf"
nom = Path(chemin).stem
sections = split_sections(extract_pages(chemin))
sortie = [f"# Exemples pour {nom}\n"]

partiels = get_partial_summaries(nom, sections)
for niveau in ["court", "moyen", "detaille"]:
    sortie.append(f"## Résumé {niveau}\n\n{final_summary(partiels, niveau)}\n")

for diff in ["facile", "moyen", "difficile"]:
    sortie.append(f"## Quiz {diff}\n")
    for i, q in enumerate(generate_quiz_document(sections, 4, diff), 1):
        sortie.append(f"**Q{i}. {q['question']}** ({q['page']})")
        for j, c in enumerate(q["choix"]):
            sortie.append(f"- {'ABCD'[j]}) {c}" + (" ✅" if j == q["bonne_index"] else ""))
        sortie.append(f"> {q['explication']}\n")

(Path(__file__).resolve().parent / "exemples.md").write_text("\n".join(sortie), encoding="utf-8")
print("eval/exemples.md créé")