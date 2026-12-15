
import streamlit as st

from formulari import mostrar_formulari
from trackingsup import mostrar_tracking
from ajuda import mostrar_ajuda

# Configuració de la pàgina
st.set_page_config(
    page_title="TMB - Objectes perduts",
    page_icon="07_isotipo_mochila.png",
    layout="wide"
)

# Estils visuals
st.markdown("""
<style>
    .capcalera {
        background-color: #D71920;
        padding: 35px 20px;
        border-radius: 6px;
        text-align: center;
        margin-bottom: 35px;
    }

    .capcalera h1 {
        color: white;
        font-size: 36px;
        font-weight: 600;
        margin: 0;
    }

    .capcalera p {
        color: white;
        font-size: 17px;
        margin-top: 10px;
        margin-bottom: 0;
    }

    .subtitol {
        text-align: center;
        font-size: 26px;
        font-weight: 600;
        margin-bottom: 30px;
    }

    .targeta {
        border-top: 4px solid #D71920;
        padding: 25px 15px 15px 15px;
        min-height: 180px;
    }

    .targeta h2 {
        font-size: 25px;
        font-weight: 600;
        margin-bottom: 15px;
    }

    .targeta p {
        font-size: 17px;
        line-height: 1.6;
        opacity: 0.8;
    }

    div.stButton > button[kind="primary"] {
        background-color: #D71920;
        color: white;
        border: none;
        border-radius: 5px;
        min-height: 48px;
        font-size: 16px;
        font-weight: 600;
    }

    div.stButton > button[kind="primary"]:hover {
        background-color: #B51218;
        color: white;
    }

    .text-ajuda {
        text-align: center;
        font-size: 15px;
        opacity: 0.8;
        margin-top: 15px;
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
            <p>Servei de gestió i recuperació
            d'objectes perduts</p>
        </div>

        <div class="subtitol">
            Com et podem ajudar?
        </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2, gap="large")

    # OPCIÓ 1: REGISTRAR OBJECTE PERDUT
    with col1:
        with st.container(border=True):

            st.markdown("""
                <div class="targeta">
                    <h2>Has perdut un objecte?</h2>
                    <p>Registra el teu objecte perdut
                    per iniciar el procés de cerca
                    i recuperació.</p>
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
                    <h2>Seguiment del teu objecte</h2>
                    <p>Consulta l'estat de la teva
                    sol·licitud i comprova si s'ha
                    localitzat el teu objecte.</p>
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
        <p class="text-ajuda">
            Necessites més informació sobre el servei?
        </p>
    """, unsafe_allow_html=True)

    _, col_ajuda, _ = st.columns([1, 1, 1])

    with col_ajuda:
        if st.button(
            "Informació sobre el servei",
            use_container_width=True
        ):
            navegar("ajuda")


# PÀGINA DEL FORMULARI
elif st.session_state["pagina"] == "formulari":

    if st.button("Tornar a l'inici"):
        navegar("inici")

    mostrar_formulari()


# PÀGINA DE SEGUIMENT
elif st.session_state["pagina"] == "trackingsup":

    if st.button("Tornar a l'inici"):
        navegar("inici")

    mostrar_tracking()


# PÀGINA D'AJUDA
elif st.session_state["pagina"] == "ajuda":

    if st.button("Tornar a l'inici"):
        navegar("inici")

    mostrar_ajuda()
