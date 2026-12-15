
import streamlit as st

from formulari import mostrar_formulari
from trackingsup import mostrar_tracking
from ajuda import mostrar_ajuda

# Configuració de la pàgina
st.set_page_config(
    page_title="TMB - Objectes Perduts",
    page_icon="🚇",
    layout="wide"
)

# Estils visuals
st.markdown("""
<style>
    .capcalera {
        background-color: #D71920;
        color: white;
        padding: 35px 20px;
        border-radius: 12px;
        text-align: center;
        margin-bottom: 30px;
    }

    .capcalera h1 {
        color: white;
        margin: 0;
        font-size: 36px;
    }

    .capcalera p {
        font-size: 18px;
        margin-top: 10px;
    }

    .icona {
        font-size: 55px;
        text-align: center;
    }

    .targeta {
        text-align: center;
        min-height: 210px;
        padding: 15px;
    }

    .targeta h2 {
        font-size: 25px;
    }

    .targeta p {
        font-size: 17px;
        opacity: 0.8;
    }

    div.stButton > button[kind="primary"] {
        background-color: #D71920;
        color: white;
        border: none;
        border-radius: 8px;
        min-height: 50px;
        font-size: 17px;
        font-weight: bold;
    }

    div.stButton > button[kind="primary"]:hover {
        background-color: #B51218;
        color: white;
    }
</style>
""", unsafe_allow_html=True)


# Inicialització de la navegació
if "pagina" not in st.session_state:
    st.session_state["pagina"] = "inici"


# Funció per canviar de pàgina
def navegar(pagina):
    st.session_state["pagina"] = pagina
    st.rerun()


# PÀGINA D'INICI
if st.session_state["pagina"] == "inici":

    st.markdown("""
        <div class="capcalera">
            <h1>TMB - Objectes perduts</h1>
            <p>Servei de gestió i recuperació d'objectes perduts</p>
        </div>
    """, unsafe_allow_html=True)

    st.markdown(
        "<h2 style='text-align:center;'>Com et podem ajudar?</h2>",
        unsafe_allow_html=True
    )

    st.write("")

    col1, col2 = st.columns(2, gap="large")

    # OPCIÓ 1: REGISTRAR OBJECTE PERDUT
    with col1:
        with st.container(border=True):

            st.markdown("""
                <div class="targeta">
                    <div class="icona">🔍</div>
                    <h2>Has perdut un objecte?</h2>
                    <p>Registra el teu objecte perdut
                    i inicia el procés de cerca.</p>
                </div>
            """, unsafe_allow_html=True)

            if st.button(
                "Anar al formulari",
                use_container_width=True,
                type="primary"
            ):
                navegar("formulari")

    # OPCIÓ 2: SEGUIMENT DE L'OBJECTE
    with col2:
        with st.container(border=True):

            st.markdown("""
                <div class="targeta">
                    <div class="icona">📋</div>
                    <h2>Seguiment del teu objecte</h2>
                    <p>Consulta l'estat de la teva sol·licitud
                    i les últimes novetats.</p>
                </div>
            """, unsafe_allow_html=True)

            if st.button(
                "Consultar seguiment",
                use_container_width=True,
                type="primary"
            ):
                navegar("trackingsup")

    # SECCIÓ D'AJUDA
    st.divider()

    st.markdown("""
        <p style="text-align:center;">
            Necessites més informació?
        </p>
    """, unsafe_allow_html=True)

    _, col_ajuda, _ = st.columns([1, 1, 1])

    with col_ajuda:
        if st.button(
            "ℹ️ Ajuda i preguntes freqüents",
            use_container_width=True
        ):
            navegar("ajuda")


# PÀGINA DEL FORMULARI
elif st.session_state["pagina"] == "formulari":

    if st.button("⬅️ Tornar a l'inici"):
        navegar("inici")

    mostrar_formulari()


# PÀGINA DE SEGUIMENT
elif st.session_state["pagina"] == "trackingsup":

    if st.button("⬅️ Tornar a l'inici"):
        navegar("inici")

    mostrar_tracking()


# PÀGINA D'AJUDA
elif st.session_state["pagina"] == "ajuda":

    if st.button("⬅️ Tornar a l'inici"):
        navegar("inici")

    mostrar_ajuda()

