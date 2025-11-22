import streamlit as st
import os
from openai import OpenAI
from pypdf import PdfReader
from docx import Document
import json

# --- CONFIGURATION DE LA PAGE (DESIGN) ---
st.set_page_config(page_title="StudyMaster AI", layout="wide", page_icon="🧠")

# CSS Personnalisé pour un look moderne et 'Focus'
st.markdown("""
<style>
    .stApp {
        background-color: #0e1117;
        color: #ffffff;
    }
    .stButton>button {
        width: 100%;
        border-radius: 10px;
        height: 3em;
        background-color: #ff4b4b;
        color: white;
        font-weight: bold;
        border: none;
    }
    .stButton>button:hover {
        background-color: #ff3333;
    }
    .flashcard {
        background-color: #262730;
        padding: 30px;
        border-radius: 15px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.3);
        text-align: center;
        font-size: 24px;
        min-height: 200px;
        display: flex;
        align-items: center;
        justify-content: center;
        margin-bottom: 20px;
        border: 1px solid #4c4c52;
    }
    .source-box {
        font-size: 12px;
        color: #888;
        margin-top: 10px;
    }
</style>
""", unsafe_allow_html=True)

# --- FONCTIONS UTILITAIRES ---

def extract_text(uploaded_file):
    """Extrait le texte de PDF ou DOCX avec haute fidélité."""
    text = ""
    if uploaded_file.name.endswith('.pdf'):
        reader = PdfReader(uploaded_file)
        for page in reader.pages:
            text += page.extract_text() + "\n"
    elif uploaded_file.name.endswith('.docx'):
        doc = Document(uploaded_file)
        for para in doc.paragraphs:
            text += para.text + "\n"
    return text

def generate_study_material(text, api_key, type="flashcards"):
    """
    Le cœur du système : Génère du contenu pédagogique via OpenAI.
    Utilise des prompts optimisés pour la mémorisation.
    """
    client = OpenAI(api_key=api_key)
    
    if type == "flashcards":
        prompt = f"""
        Tu es un expert en pédagogie et neurosciences de l'apprentissage. 
        Analyse le texte suivant issu d'un cours. Crée 5 flashcards (Question / Réponse).
        
        Règles CRITIQUES :
        1. La réponse doit être concise mais précise.
        2. Si possible, inclus un moyen mnémotechnique (phrase drôle, acronyme, image mentale) dans la réponse pour aider la mémorisation.
        3. Réponds EXCLUSIVEMENT au format JSON valide : [{{"question": "...", "reponse": "...", "mnemo": "..."}}]
        
        Texte : {text[:3000]}... (tronqué pour optimisation)
        """
    else: # Quiz
        prompt = f"""
        Tu es un professeur d'université rigoureux. Crée un quiz à choix multiples (QCM) de 3 questions basé sur ce texte.
        Le but est de vérifier la compréhension profonde.
        
        Réponds EXCLUSIVEMENT au format JSON valide : 
        [{{"question": "...", "options": ["A", "B", "C", "D"], "answer": "A", "explication": "..."}}]
        
        Texte : {text[:3000]}...
        """

    response = client.chat.completions.create(
        model="gpt-4o-mini", # Modèle rapide et économique
        messages=[{"role": "system", "content": "Tu es un assistant JSON strict."},
                  {"role": "user", "content": prompt}],
        response_format={"type": "json_object"}
    )
    
    try:
        return json.loads(response.choices[0].message.content)
    except:
        # Fallback si le JSON est mal formaté (rare avec gpt-4o)
        return {"data": []}

# --- INTERFACE PRINCIPALE ---

def main():
    st.title("🧠 StudyMaster AI - Le Révisionneur Ultime")
    st.caption("Transforme tes cours en savoir indestructible grâce à l'IA.")

    # Sidebar pour la config
    with st.sidebar:
        st.header("⚙️ Configuration")
        api_key = st.text_input("Clé API OpenAI", type="password", help="Nécessaire pour l'intelligence du système.")
        st.info("Pas de clé ? Inscris-toi sur platform.openai.com. C'est le moteur le plus performant.")
        
        st.divider()
        st.markdown("### 📂 Tes Fichiers")
        uploaded_file = st.file_uploader("Dépose ton cours (PDF, DOCX)", type=['pdf', 'docx'])

    if not api_key:
        st.warning("⚠️ Veuillez entrer votre clé API OpenAI dans la barre latérale pour activer le cerveau de l'IA.")
        return

    if uploaded_file is not None:
        if 'material' not in st.session_state:
            st.session_state.material = None
        
        # Extraction et Analyse
        with st.spinner('Analyse scientifique du document en cours...'):
            text = extract_text(uploaded_file)
            st.success(f"Document chargé : {len(text)} caractères détectés.")

        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("⚡ Générer Flashcards (Répétition Espacée)"):
                data = generate_study_material(text, api_key, "flashcards")
                # Gestion structure JSON parfois imbriquée
                st.session_state.material = data.get('flashcards', data.get('data', list(data.values())[0]))
                st.session_state.mode = "flashcards"
        
        with col2:
            if st.button("📝 Générer un Quiz de Validation"):
                data = generate_study_material(text, api_key, "quiz")
                st.session_state.material = data.get('questions', data.get('quiz', list(data.values())[0]))
                st.session_state.mode = "quiz"

        st.divider()

        # AFFICHAGE DU CONTENU
        if st.session_state.get('material'):
            items = st.session_state.material
            
            if st.session_state.mode == "flashcards":
                st.subheader("🗂️ Tes Flashcards Mnémotechniques")
                
                # Navigation dans les cartes
                if 'card_idx' not in st.session_state: st.session_state.card_idx = 0
                
                # Barre de progression
                progress = (st.session_state.card_idx + 1) / len(items)
                st.progress(progress)

                current_card = items[st.session_state.card_idx]
                
                # La Carte
                with st.container():
                    st.markdown(f"<div class='flashcard'><b>Q: {current_card['question']}</b></div>", unsafe_allow_html=True)
                    
                    # Bouton pour révéler
                    if st.button("👁️ Révéler la réponse"):
                        st.markdown(f"""
                        <div style='background-color: #1e2128; padding: 20px; border-radius: 10px; border-left: 5px solid #00c853;'>
                            <h3>💡 Réponse :</h3>
                            <p style='font-size:18px'>{current_card['reponse']}</p>
                            <hr>
                            <p style='color: #ffa726;'><i>🧠 Mnémotechnique : {current_card.get('mnemo', 'Aucun')}</i></p>
                        </div>
                        """, unsafe_allow_html=True)

                # Navigation
                c1, c2, c3 = st.columns([1, 2, 1])
                if c1.button("Précédent") and st.session_state.card_idx > 0:
                    st.session_state.card_idx -= 1
                    st.rerun()
                if c3.button("Suivant") and st.session_state.card_idx < len(items) - 1:
                    st.session_state.card_idx += 1
                    st.rerun()

            elif st.session_state.mode == "quiz":
                st.subheader("📝 Quiz de Validation des Acquis")
                score = 0
                for idx, q in enumerate(items):
                    st.markdown(f"**Question {idx+1}: {q['question']}**")
                    user_answer = st.radio(f"Choix pour Q{idx+1}", q['options'], key=f"q{idx}")
                    
                    if st.checkbox(f"Valider Q{idx+1}", key=f"check{idx}"):
                        if user_answer.startswith(q['answer']) or user_answer == q['answer']: # Gestion simple
                            st.success("✅ Correct !")
                        else:
                            st.error(f"❌ Faux. La bonne réponse était {q['answer']}")
                            st.info(f"ℹ️ Explication : {q['explication']}")
                    st.divider()

if __name__ == "__main__":
    main()
