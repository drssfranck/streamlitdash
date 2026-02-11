import streamlit as st
from snowflake.snowpark.context import get_active_session
import uuid
import pandas as pd

# ==========================================
# CONFIGURATION PAGE
# ==========================================
st.set_page_config(
    page_title="SnowChat Cortex",
    page_icon="🧠",
    layout="wide"
)

# ==========================================
# SESSION SNOWPARK
# ==========================================
# ==========================================
# SESSION SNOWPARK
# ==========================================
session = get_active_session()


# ==========================================
# CONSTANTES
# ==========================================
SYSTEM_PROMPT = "Tu es un assistant IA utile, poli et concis. Réponds en français."
MAX_HISTORY = 6

AVAILABLE_MODELS = [
    "mistral-large2",
    "llama3-70b",
    "llama3-8b",
    "mixtral-8x7b",
    "snowflake-arctic",
    "jamba-1.5-large"
]

# ==========================================
# INITIALISATION SESSION STATE
# ==========================================
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = str(uuid.uuid4())

if "model" not in st.session_state:
    st.session_state.model = "mistral-large2"

if "temperature" not in st.session_state:
    st.session_state.temperature = 0.7

# ==========================================
# CREATION TABLE SI ABSENTE
# ==========================================
session.sql("""
CREATE TABLE IF NOT EXISTS CONVERSATION_LOG (
    conversation_id STRING,
    timestamp TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    role STRING,
    content STRING
)
""").collect()

# ==========================================
# FONCTIONS
# ==========================================
def build_prompt(messages):
    """Construit un prompt propre pour Cortex"""
    
    history = messages[-MAX_HISTORY:] if len(messages) > MAX_HISTORY else messages
    
    prompt = ""
    for msg in history:
        if msg["role"] == "system":
            prompt += f"SYSTEM: {msg['content']}\n"
        elif msg["role"] == "user":
            prompt += f"USER: {msg['content']}\n"
        elif msg["role"] == "assistant":
            prompt += f"ASSISTANT: {msg['content']}\n"
    
    prompt += "ASSISTANT: "
    return prompt


def call_cortex(model, prompt):
    """
    Appel Cortex compatible universel (2 paramètres).
    """

    query = f"""
        SELECT SNOWFLAKE.CORTEX.COMPLETE(
            '{model}',
            $$ {prompt} $$
        ) AS RESPONSE
    """

    result = session.sql(query).collect()
    return result[0]["RESPONSE"]



def save_message(role, content):
    """Sauvegarde en base sécurisée"""
    
    query = f"""
        INSERT INTO CONVERSATION_LOG (conversation_id, role, content)
        VALUES (
            '{st.session_state.conversation_id}',
            '{role}',
            $$ {content} $$
        )
    """
    session.sql(query).collect()


def export_conversation():
    """Export CSV"""
    
    df = pd.DataFrame([
        msg for msg in st.session_state.messages
        if msg["role"] != "system"
    ])
    
    if not df.empty:
        return df.to_csv(index=False).encode("utf-8")
    return None


# ==========================================
# SIDEBAR
# ==========================================
with st.sidebar:
    
    st.title("🧠 SnowChat Cortex")
    st.markdown("---")
    
    st.subheader("🤖 Modèle")
    st.session_state.model = st.selectbox(
        "Choisissez un modèle",
        AVAILABLE_MODELS,
        index=AVAILABLE_MODELS.index(st.session_state.model)
    )
    
    st.subheader("🌡️ Température")
    st.session_state.temperature = st.slider(
        "Créativité",
        0.0,
        1.5,
        st.session_state.temperature,
        0.1
    )
    
    st.markdown("---")
    
    if st.button("🔄 Nouveau Chat", use_container_width=True):
        st.session_state.messages = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
        st.session_state.conversation_id = str(uuid.uuid4())
        st.rerun()
    
    st.caption(f"🆔 ID: `{st.session_state.conversation_id[:8]}...`")
    
    csv_data = export_conversation()
    if csv_data:
        st.download_button(
            "📥 Export CSV",
            csv_data,
            file_name=f"chat_{st.session_state.conversation_id[:8]}.csv",
            mime="text/csv",
            use_container_width=True
        )

# ==========================================
# INTERFACE PRINCIPALE
# ==========================================
st.title("💬 SnowChat Cortex")
st.caption("Assistant conversationnel propulsé par Snowflake Cortex")

# Affichage des messages
for message in st.session_state.messages:
    if message["role"] != "system":
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

# ==========================================
# INPUT UTILISATEUR
# ==========================================
if prompt := st.chat_input("Posez votre question..."):

    # Ajouter message utilisateur
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    with st.chat_message("user"):
        st.markdown(prompt)

    try:
        save_message("user", prompt)
    except:
        st.warning("⚠️ Sauvegarde échouée (droits ?)")

    # Construction prompt
    final_prompt = build_prompt(st.session_state.messages)

    # Appel modèle
    with st.chat_message("assistant"):
        with st.spinner("Réflexion en cours..."):

            try:
                response = call_cortex(
                    st.session_state.model,
                    final_prompt
                )
            except Exception as e:
                st.error(f"Erreur Cortex : {str(e)[:150]}")
                response = "Une erreur est survenue."

        st.markdown(response)

    # Ajouter réponse session
    st.session_state.messages.append(
        {"role": "assistant", "content": response}
    )

    try:
        save_message("assistant", response)
    except:
        pass

# ==========================================
# FOOTER
# ==========================================
st.markdown("---")
st.caption("⚡ 100% Snowflake • Snowpark • Cortex • Sans OpenAI")
