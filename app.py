"""Interface Streamlit : résumés, quiz, chatbot."""
from pathlib import Path

import streamlit as st

from src.chatbot import answer
from src.chunking import chunk_pages, split_sections
from src.indexing import index_document, is_indexed
from src.ingestion import extract_pages
from src.quiz import generate_quiz_document
from src.summarizer import final_summary, get_partial_summaries

ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

st.set_page_config(page_title="Assistant pédagogique", page_icon="🎓", layout="wide")
st.title("🎓 Assistant pédagogique")


@st.cache_resource(show_spinner="Lecture et indexation du document...")
def prepare_document(pdf_path: str) -> dict:
    """Extraction + découpage + indexation (une seule fois par document)."""
    nom = Path(pdf_path).stem
    pages = extract_pages(pdf_path)
    sections = split_sections(pages)
    chunks = chunk_pages(pages, nom)
    if not is_indexed(nom):
        index_document(nom, chunks)
    return {"name": nom, "pages": len(pages), "sections": sections, "n_chunks": len(chunks)}


def afficher_sources(sources: list[dict]):
    with st.expander("📎 Passages utilisés"):
        for s in sources:
            st.markdown(f"**{s['doc']}, p.{s['page']}** (distance {s['distance']:.2f})")
            st.caption(s["text"][:400] + "...")


# ---------- Barre latérale : choix du document ----------
with st.sidebar:
    st.header("📚 Cours")
    fichier = st.file_uploader("Téléverser un cours (PDF)", type="pdf")
    if fichier is not None:
        destination = RAW_DIR / fichier.name
        if not destination.exists():
            destination.write_bytes(fichier.getbuffer())
            st.success("Fichier ajouté : choisis-le dans la liste ci-dessous.")

    pdfs = sorted(RAW_DIR.glob("*.pdf"))
    if not pdfs:
        st.info("Ajoute un PDF pour commencer.")
        st.stop()
    choix = st.selectbox("Document actif", pdfs, format_func=lambda p: p.name)
    try:
        doc = prepare_document(str(choix))
    except Exception as e:
        st.error(f"Impossible de lire ce PDF : {e}")
        st.stop()
    st.caption(f"{doc['pages']} pages · {len(doc['sections'])} sections · {doc['n_chunks']} chunks")

tab1, tab2, tab3 = st.tabs(["📝 Résumé", "❓ Quiz", "💬 Chatbot"])

# ---------- Onglet 1 : Résumé ----------
with tab1:
    niveau = st.radio("Niveau de détail", ["court", "moyen", "detaille"], horizontal=True,
                      format_func={"court": "Court", "moyen": "Moyen", "detaille": "Détaillé"}.get)
    cle = f"resume_{doc['name']}_{niveau}"
    if st.button("Générer le résumé"):
        try:
            with st.spinner("Résumé en cours (la 1re fois, cela peut prendre quelques minutes)..."):
                partiels = get_partial_summaries(doc["name"], doc["sections"])
                st.session_state[cle] = final_summary(partiels, niveau)
        except Exception as e:
            st.error(f"Erreur : {e}")
    if st.session_state.get(cle):
        st.markdown(st.session_state[cle])
        st.download_button("⬇️ Télécharger", st.session_state[cle],
                           file_name=f"resume_{doc['name']}_{niveau}.md", mime="text/markdown")

# ---------- Onglet 2 : Quiz ----------
with tab2:
    c1, c2 = st.columns(2)
    n = c1.slider("Nombre de questions", 3, 10, 5)
    difficulte = c2.selectbox("Difficulté", ["facile", "moyen", "difficile"], index=1)
    if st.button("Générer le quiz"):
        try:
            with st.spinner("Génération du quiz..."):
                quiz = generate_quiz_document(doc["sections"], n, difficulte)
            if quiz:
                st.session_state["quiz"] = quiz
                st.session_state["quiz_doc"] = doc["name"]
                st.session_state["quiz_id"] = st.session_state.get("quiz_id", 0) + 1
            else:
                st.warning("Le LLM n'a pas produit de quiz valide. Réessaie.")
        except Exception as e:
            st.error(f"Erreur : {e}")

    quiz = st.session_state.get("quiz")
    if quiz and st.session_state.get("quiz_doc") == doc["name"]:
        qid = st.session_state["quiz_id"]
        with st.form(f"quiz_form_{qid}"):
            reponses = []
            for i, q in enumerate(quiz):
                st.markdown(f"**Q{i + 1}. {q['question']}**")
                reponses.append(st.radio("Réponse", q["choix"], index=None, key=f"q{qid}_{i}",
                                         label_visibility="collapsed"))
            corriger = st.form_submit_button("✅ Corriger")
        if corriger:
            score = 0
            for i, (q, rep) in enumerate(zip(quiz, reponses)):
                bonne = q["choix"][q["bonne_index"]]
                if rep == bonne:
                    score += 1
                    st.success(f"Q{i + 1} : correct")
                else:
                    st.error(f"Q{i + 1} : incorrect. Bonne réponse : {bonne}")
                if q["explication"]:
                    st.caption(f"💡 {q['explication']} ({q['page']})")
            st.subheader(f"Score : {score}/{len(quiz)}")

# ---------- Onglet 3 : Chatbot ----------
with tab3:
    messages = st.session_state.setdefault("chat", {}).setdefault(doc["name"], [])
    for m in messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m.get("sources"):
                afficher_sources(m["sources"])

    if question := st.chat_input("Pose une question sur le cours"):
        messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            try:
                with st.spinner("Recherche dans le cours..."):
                    res = answer(question, doc=doc["name"])
                st.markdown(res["answer"])
                sources = res["sources"] if res["in_scope"] else []
                if sources:
                    afficher_sources(sources)
                messages.append({"role": "assistant", "content": res["answer"], "sources": sources})
            except Exception as e:
                st.error(f"Erreur : {e}")