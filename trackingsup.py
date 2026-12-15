import streamlit as st
from supabase import Client, create_client


# 1. Connexió a Supabase usant les dades de secrets.toml
@st.cache_resource
def init_supabase() -> Client:
  url = st.secrets["SUPABASE_URL"]
  key = st.secrets["SUPABASE_KEY"]
  return create_client(url, key)


supabase = init_supabase()


def dibuixar_passos_tracking(fase: int):
  passos = [
      "Objecte registrat",
      "Match trobat",
      "En trànsit",
      "Punt de recollida",
      "Objecte entregat",
  ]

  # CSS per als cercles, les línies i l'animació de parpelleig
  css = """
    <style>
    @keyframes pulse-red {
        0% {
            box-shadow: 0 0 0 0 rgba(230, 57, 70, 0.75);
            transform: scale(1);
        }
        50% {
            box-shadow: 0 0 0 12px rgba(230, 57, 70, 0);
            transform: scale(1.08);
        }
        100% {
            box-shadow: 0 0 0 0 rgba(230, 57, 70, 0);
            transform: scale(1);
        }
    }

    .tracking-wrapper {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        margin: 40px 0 30px 0;
        padding: 10px;
        width: 100%;
    }

    .step-item {
        display: flex;
        flex-direction: column;
        align-items: center;
        text-align: center;
        width: 110px;
        z-index: 2;
    }

    .circle {
        width: 36px;
        height: 36px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: bold;
        color: white;
        font-size: 14px;
        transition: all 0.3s ease;
    }

    .circle-red {
        background-color: #E63946;
        border: 3px solid #E63946;
    }

    .circle-blinking {
        background-color: #E63946;
        border: 3px solid #FF8FA3;
        animation: pulse-red 1.6s infinite;
    }

    .circle-gray {
        background-color: #D3D3D3;
        border: 3px solid #B0B0B0;
        color: #555;
    }

    .step-label {
        margin-top: 12px;
        font-size: 13px;
        font-weight: 600;
        line-height: 1.3;
    }

    .label-active {
        color: #E63946;
    }

    .label-inactive {
        color: #888888;
        font-weight: 400;
    }

    .connector-line {
        flex-grow: 1;
        height: 0;
        margin-top: 17px; /* Centrat verticalment amb el cercle de 36px */
        margin-left: -25px;
        margin-right: -25px;
        z-index: 1;
    }

    .line-red {
        border-top: 4px solid #E63946;
    }

    .line-gray {
        border-top: 4px dashed #CCCCCC;
    }
    </style>
    """

  # Construcció dinàmica de l'HTML
  html_parts = [css, '<div class="tracking-wrapper">']

  for i, titol in enumerate(passos):
    # Determinar l'estat del cercle actual
    if fase == 4:
      # Tot entregat: tots els cercles en vermell fix (sense parpellejar)
      classe_cercle = "circle-red"
      classe_text = "label-active"
    elif i < fase:
      # Fases ja superades: vermell fix
      classe_cercle = "circle-red"
      classe_text = "label-active"
    elif i == fase:
      # Fase actual: vermell parpellejant
      classe_cercle = "circle-blinking"
      classe_text = "label-active"
    else:
      # Fases pendents: gris
      classe_cercle = "circle-gray"
      classe_text = "label-inactive"

    # Afegir el node del cercle + text
    html_parts.append(f"""
            <div class="step-item">
                <div class="circle {classe_cercle}">{i + 1}</div>
                <div class="step-label {classe_text}">{titol}</div>
            </div>
        """)

    # Afegir la línia connectora entre el cercle actual (i) i el següent (i + 1)
    if i < len(passos) - 1:
      # Si ja hem arribat o superat la fase següent (i + 1), la línia és vermella contínua
      if fase >= i + 1:
        classe_linia = "line-red"
      else:
        classe_linia = "line-gray"

      html_parts.append(f'<div class="connector-line {classe_linia}"></div>')

  html_parts.append("</div>")

  # Renderitzar tot el bloc HTML sense salts de línia que Streamlit pugui malinterpretar
  st.markdown("".join(html_parts), unsafe_allow_html=True)


def mostrar_tracking():
  st.title("Seguiment del teu Objecte Perdut")
  st.write("Introdueix l'identificador de la teva sol·licitud")

  # Entrada per a l'ID
  search_input = st.text_input("Identificador:", placeholder="Ex: 70372101")

  if st.button("Buscar sol·licitud", type="primary"):
    if not search_input.strip():
      st.warning("⚠️ Per favor, escriu un identificador vàlid.")
      return

    with st.spinner("Comprovant identificador a la base de dades..."):
      response = (
          supabase.table("lost_requests")
          .select("*")
          .eq("taking_code", search_input.strip())
          .execute()
      )

    # CONTROL D'ERROR: Si no es troba cap registre
    if not response.data or len(response.data) == 0:
      st.error(
          f"L'identificador **'{search_input}'** no existeix a la nostra base"
          " de dades. Si us plau, revisa-ho."
      )
      return

    # Si EXISTEIX, agafem la informació trobada
    sollicitud = response.data[0]
    st.success(
        f"Sol·licitud trobada: `{sollicitud.get('taking_code')}`"
    )

    # 5. Determinar la fase segons el valor numèric de la columna 'match'
    raw_match = sollicitud.get("match")

    try:
      fase = int(raw_match) if raw_match is not None else 0
    except (ValueError, TypeError):
      fase = 0

    # Assegurem que la fase estigui dins del rang 0..4
    fase = max(0, min(fase, 4))

    # Missatges informatius segons l'estat
    missatges_estat = {
        0: (
            "**Cercant coincidències...** La teva sol·licitud està registrada i activa al sistema. "
            "Rebràs un correu electrònic automàticament quan trobem una coincidència amb el teu objecte."
        ),
        1: (
            "**Objecte localitzat!** Hem trobat un objecte que coincideix amb la teva descripció. "
            "Aviat iniciarem el trasllat i rebràs un nou correu electrònic quan l'objecte s'enviï cap a l'estació de La Sagrada Família."
        ),
        2: (
            "**En trànsit:** El teu objecte s'està traslladant cap a l'oficina d'atenció al client de La Sagrada Família. "
            "T'avisarem per correu electrònic tan bon punt arribi a l'estació perquè el puguis venir a recollir."
        ),
        3: (
            "**Llest per recollir!** L'objecte ja ha arribat a l'estació de metro de **La Sagrada Família**. "
            "Ja pots passar a recollir-lo pel punt d'atenció al client (recorda portar el teu DNI/NIE i aquest codi de seguiment)."
        ),
        4: (
            "**Entregat:** L'objecte ja ha estat retornat correctament al seu propietari i la sol·licitud s'ha tancat."
        ),
    }

    if fase == 0:
      st.info(missatges_estat[fase])
    else:
      st.success(missatges_estat[fase])

    # 6. Dibuixar la línia de temps visual
    dibuixar_passos_tracking(fase)
