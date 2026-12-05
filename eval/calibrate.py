"""Mesure la meilleure distance par catégorie de question et propose un seuil."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.chatbot import retrieve  # noqa: E402

doc = Path(sys.argv[1]).stem if len(sys.argv) > 1 else "cours"
questions = json.loads((Path(__file__).resolve().parent / "questions.json").read_text(encoding="utf-8"))

groupes = {"dans_le_cours": [], "hors_cours": []}
for q in questions:
    d = retrieve(q["question"], k=1, doc=doc)[0]["distance"]
    cle = "hors_cours" if q["categorie"] == "hors_cours" else "dans_le_cours"
    groupes[cle].append(d)
    print(f"{d:.3f}  [{q['categorie']}]  {q['question']}")

for nom, v in groupes.items():
    print(f"\n{nom}: min={min(v):.3f}  max={max(v):.3f}")
haut, bas = max(groupes["dans_le_cours"]), min(groupes["hors_cours"])
if haut < bas:
    print(f"\nSeuil conseillé : {(haut + bas) / 2:.3f}  (groupes séparables)")
else:
    print("\nLes deux groupes se chevauchent : aucun seuil ne sépare tout (à signaler dans le rapport).")