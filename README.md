# Assistant pédagogique (résumés, quiz, chatbot RAG)
Master DSSD – Projet NLP n°2

## Prérequis
Python 3.10+, une clé API Groq (gratuite) ou un LLM local via Ollama.

## Installation
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
Crée un fichier `.env` (voir `.env.example`) avec LLM_API_KEY, LLM_BASE_URL, LLM_MODEL.

## Exécution
Place un PDF dans `data/raw/`, puis : `streamlit run app.py`

## Structure
src/ (ingestion, chunking, indexing, llm, summarizer, quiz, chatbot), app.py, eval/, report/