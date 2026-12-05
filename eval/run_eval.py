"""Évalue le chatbot sur eval/questions.json et écrit eval/results.csv (à compléter à la main)."""
import csv
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.chatbot import answer  # noqa: E402

doc = Path(sys.argv[1]).stem if len(sys.argv) > 1 else "cours"
dossier = Path(__file__).resolve().parent
questions = json.loads((dossier / "questions.json").read_text(encoding="utf-8"))

lignes, stats = [], {}
for q in questions:
    res = answer(q["question"], doc=doc)
    pages_trouvees = {s["page"] for s in res["sources"]}
    if q["categorie"] == "hors_cours":
        ok = not res["in_scope"]                       # on attend un refus
    else:
        ok = res["in_scope"] and bool(pages_trouvees & set(q["pages"]))  # on attend le bon passage
    stats.setdefault(q["categorie"], []).append(ok)
    lignes.append([q["categorie"], q["question"], res["sources"][0]["distance"] if res["sources"] else "",
                   res["in_scope"], ok, res["answer"].replace("\n", " "), "", "", ""])
    time.sleep(2)  # évite la limite de débit de l'API gratuite

with open(dossier / "results.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["categorie", "question", "distance", "dans_le_cours", "retrieval_ou_refus_ok",
                "reponse", "reponse_exacte(0/1)", "source_ok(0/1)", "hallucination(0/1)"])
    w.writerows(lignes)

for cat, v in stats.items():
    print(f"{cat}: {sum(v)}/{len(v)} corrects")