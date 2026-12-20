import phonenumbers
from phonenumbers import geocoder
import json
from pathlib import Path
import secrets
import re

import streamlit as st
from supabase import create_client

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


# -------------------------------------------------------------
# CONNEXIÓ AMB SUPABASE
# -------------------------------------------------------------
supabase_url = st.secrets["SUPABASE_URL"].strip().rstrip("/")

# Per si s'ha copiat accidentalment la URL de la REST API
if "/rest/v1" in supabase_url:
    supabase_url = supabase_url.split("/rest/v1")[0]

supabase_key = st.secrets["SUPABASE_KEY"].strip()

supabase = create_client(
    supabase_url,
    supabase_key
)


# -------------------------------------------------------------
# CARREGAR DADES
# -------------------------------------------------------------
@st.cache_data
def carregar_cataleg():
    ruta = Path(__file__).parent / "cataleg.json"

    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)


data = carregar_cataleg()


# -------------------------------------------------------------
# LÍNIES DE TRANSPORT
# -------------------------------------------------------------
lineas = data.get("transporte", {}).get("lineas", [])

METRO_LINES = [
    l["id"]
    for l in lineas
    if l.get("medio") == "metro"
    and l.get("activa", True)
]

BUS_LINES = [
    l["nombre"]
    for l in lineas
    if l.get("medio") == "bus"
    and l.get("activa", True)
]


# -------------------------------------------------------------
# TAXONOMIA
# -------------------------------------------------------------
subcats_comunes = data.get(
    "subcategories_comunes",
    ["Altres", "No identificable"]
)

TAXONOMIA = {
    cat["nombre"]:
        cat.get("subcategorias", [])
        + [
            s
            for s in subcats_comunes
            if s not in cat.get("subcategorias", [])
        ]

    for cat in data.get("categorias", [])
}


# -------------------------------------------------------------
# FUNCIONS DE VALIDACIÓ
# -------------------------------------------------------------
def email_valid(email):
    """
    Comprova una estructura bàsica de correu:
    text@text.domini
    """
    email = email.strip()

    if len(email) < 6:
        return False

    patro = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

    return re.match(patro, email) is not None


def telefon_valid(telefon, pais):
    try:
        if not re.fullmatch(r"[0-9\s().-]+", telefon):
            return False

        numero = phonenumbers.parse(telefon, pais)

        return (
            phonenumbers.is_valid_number(numero)
            and phonenumbers.is_valid_number_for_region(
                numero, pais
            )
        )

    except phonenumbers.NumberParseException:
        return False


def formatar_telefon(telefon, pais):
    numero = phonenumbers.parse(telefon, pais)

    return phonenumbers.format_number(
        numero,
        phonenumbers.PhoneNumberFormat.E164
    )

# -------------------------------------------------------------
# MAIL
# -------------------------------------------------------------

def enviar_email_confirmacio(destinatari_email, tracking_code, dades):
    """
    Envia un correu electrònic a l'usuari amb el número de seguiment
    i un resum de les dades registrades.
    """
    sender_email = st.secrets.get("SMTP_EMAIL", "")
    sender_password = st.secrets.get("SMTP_PASSWORD", "")

    if not sender_email:
        st.error("Error als Secrets: No s'ha trobat 'SMTP_EMAIL'. Revisa el fitxer secrets.toml.")
        return False
    if not sender_password:
        st.error("Error als Secrets: No s'ha trobat 'SMTP_PASSWORD'. Revisa el fitxer secrets.toml.")
        return False

    try:
        smtp_server = "smtp.gmail.com"
        smtp_port = 587
        app_url = "https://tmb-lost-and-found-b2tajzh2jib3hzdg8t8hsc.streamlit.app"

        # Preparem els textos de llistes i camps opcionals
        linies_txt = ", ".join(dades.get("lines", [])) or "No indicat"
        colors_txt = ", ".join(dades.get("colors", [])) or "No indicat"
        tags_txt = ", ".join(dades.get("tags", [])) or "Cap"
        marca_txt = dades.get("brand") or "No indicada"
        descripcio_txt = dades.get("description") or "No indicada"
        telefon_txt = dades.get("contact_phone") or "No indicat"

        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"TMB - Confirmació de sol·licitud ({tracking_code})"
        msg["From"] = f"TMB Objectes Perduts <{sender_email}>"
        msg["To"] = destinatari_email

        html_content = f"""
        <html>
          <body style="font-family: Arial, sans-serif; color: #333333; line-height: 1.6;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #e0e0e0; border-radius: 8px;">
              <h2 style="color: #d32f2f;">TMB - Registre d'Objecte Perdut</h2>
              <p>Hola,</p>
              <p>Hem rebut correctament la teva sol·licitud per a la localització d'un objecte perdut a la xarxa de TMB.</p>
              
              <div style="background-color: #f9f9f9; padding: 15px; border-left: 4px solid #d32f2f; margin: 20px 0;">
                <p style="margin: 0; font-size: 14px; color: #666666;">El teu número de seguiment és:</p>
                <h3 style="margin: 5px 0 0 0; color: #111111; font-size: 24px;">{tracking_code}</h3>
              </div>

              <p><strong>Què passarà ara?</strong> Estem revisant la nostra base de dades i rebràs un correu electrònic automàticament tan bon punt trobem una coincidència amb el teu objecte.</p>

              <h3 style="color: #111111; border-bottom: 1px solid #e0e0e0; padding-bottom: 5px; margin-top: 25px;">Resum de la teva sol·licitud</h3>
              <table style="width: 100%; border-collapse: collapse; font-size: 14px;">
                <tr>
                  <td style="padding: 6px 0; color: #666666; width: 35%;"><strong>Dia de la pèrdua:</strong></td>
                  <td style="padding: 6px 0;">{dades.get("loss_date", "")}</td>
                </tr>
                <tr>
                  <td style="padding: 6px 0; color: #666666;"><strong>Transport:</strong></td>
                  <td style="padding: 6px 0;">{dades.get("transport", "")}</td>
                </tr>
                <tr>
                  <td style="padding: 6px 0; color: #666666;"><strong>Línia / Línies:</strong></td>
                  <td style="padding: 6px 0;">{linies_txt}</td>
                </tr>
                <tr>
                  <td style="padding: 6px 0; color: #666666;"><strong>Categoria:</strong></td>
                  <td style="padding: 6px 0;">{dades.get("category", "")}</td>
                </tr>
                <tr>
                  <td style="padding: 6px 0; color: #666666;"><strong>Subcategoria:</strong></td>
                  <td style="padding: 6px 0;">{dades.get("subcategory", "")}</td>
                </tr>
                <tr>
                  <td style="padding: 6px 0; color: #666666;"><strong>Colors:</strong></td>
                  <td style="padding: 6px 0;">{colors_txt}</td>
                </tr>
                <tr>
                  <td style="padding: 6px 0; color: #666666;"><strong>Marca:</strong></td>
                  <td style="padding: 6px 0;">{marca_txt}</td>
                </tr>
                <tr>
                  <td style="padding: 6px 0; color: #666666;"><strong>Etiquetes:</strong></td>
                  <td style="padding: 6px 0;">{tags_txt}</td>
                </tr>
                <tr>
                  <td style="padding: 6px 0; color: #666666; vertical-align: top;"><strong>Descripció:</strong></td>
                  <td style="padding: 6px 0;">{descripcio_txt}</td>
                </tr>
                <tr>
                  <td style="padding: 6px 0; color: #666666;"><strong>Telèfon de contacte:</strong></td>
                  <td style="padding: 6px 0;">{telefon_txt}</td>
                </tr>
              </table>

              <p style="margin-top: 25px;">Pots comprovar l'estat de la teva sol·licitud a la nostra plataforma:</p>
              <p style="text-align: center; margin: 25px 0;">
                <a href="{app_url}" style="background-color: #d32f2f; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px; font-weight: bold; display: inline-block;">
                  TMB - Objectes Perduts
                </a>
              </p>
            </div>
          </body>
        </html>
        """
        msg.attach(MIMEText(html_content, "html"))

        # Connexió SMTP
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, destinatari_email, msg.as_string())
        server.quit()
        return True

    except Exception as e:
        st.error(f"Error de connexió/enviament SMTP: {e}")
        return False

# -------------------------------------------------------------
# FORMULARI
# -------------------------------------------------------------
def mostrar_formulari():

    st.title("TMB - Objectes perduts")

    st.write(
        "Formulari per registrar una reclamació "
        "d'un objecte perdut a la xarxa de TMB."
    )

    st.caption("* Camps obligatoris")


    # =========================================================
    # 1. DADES DE LA PÈRDUA
    # =========================================================
    st.subheader("1. Dades de la pèrdua")

    loss_date = st.date_input(
        "Dia de la pèrdua *",
        value=None
    )

    transport = st.radio(
        "Mitjà de transport *",
        [
            "Metro",
            "Bus",
            "Metro + Bus"
        ],
        horizontal=True,
        index=None
    )


    # Inicialitzem les dues llistes
    metro_lines_selected = []
    bus_lines_selected = []


    # ---------------------------------------------------------
    # NOMÉS METRO
    # ---------------------------------------------------------
    if transport == "Metro":

        metro_lines_selected = st.multiselect(
            "Línia o línies de metro *",
            METRO_LINES,
            max_selections=2,
            placeholder="Tria fins a 2 línies..."
        )


    # ---------------------------------------------------------
    # NOMÉS BUS
    # ---------------------------------------------------------
    elif transport == "Bus":

        bus_lines_selected = st.multiselect(
            "Línia o línies d'autobús *",
            BUS_LINES,
            max_selections=2,
            placeholder="Tria fins a 2 línies..."
        )


    # ---------------------------------------------------------
    # METRO + BUS
    # ---------------------------------------------------------
    elif transport == "Metro + Bus":

        metro_lines_selected = st.multiselect(
            "Línia de metro *",
            METRO_LINES,
            max_selections=1,
            placeholder="Tria una línia de metro..."
        )

        bus_lines_selected = st.multiselect(
            "Línia d'autobús *",
            BUS_LINES,
            max_selections=1,
            placeholder="Tria una línia d'autobús..."
        )


    # ---------------------------------------------------------
    # ENCARA NO HA TRIAT TRANSPORT
    # ---------------------------------------------------------
    else:

        st.multiselect(
            "Línia o línies *",
            [],
            placeholder="Primer selecciona el mitjà de transport",
            disabled=True
        )


    st.divider()


    # =========================================================
    # 2. CARACTERÍSTIQUES DE L'OBJECTE
    # =========================================================
    st.subheader("2. Característiques de l'objecte")

    category = st.selectbox(
        "Categoria *",
        list(TAXONOMIA.keys()),
        index=None,
        placeholder="Tria una categoria..."
    )


    # ---------------------------------------------------------
    # SUBCATEGORIA DEPENENT DE LA CATEGORIA
    # ---------------------------------------------------------
    if category:

        subcategory = st.selectbox(
            "Subcategoria *",
            TAXONOMIA[category],
            index=None,
            placeholder="Tria una subcategoria..."
        )

    else:

        subcategory = None

        st.selectbox(
            "Subcategoria *",
            [],
            index=None,
            placeholder="Primer selecciona una categoria",
            disabled=True
        )


    # ---------------------------------------------------------
    # COLORS
    # ---------------------------------------------------------
    colors_selected = st.multiselect(
        "Colors principals (màxim 2) *",
        data.get("colors", []),
        max_selections=data.get("max_colors", 2),
        placeholder="Tria almenys un color..."
    )


    # ---------------------------------------------------------
    # MARCA
    # ---------------------------------------------------------
    brand = st.text_input(
        "Marca",
        max_chars=data.get("max_marca", 100)
    )


    st.divider()


    # =========================================================
    # 3. DETALLS I ETIQUETES VISUALS
    # =========================================================
    st.subheader("3. Detalls i etiquetes visuals")


    # ---------------------------------------------------------
    # ETIQUETES
    # ---------------------------------------------------------
    tags = st.multiselect(
        "Etiquetes",
        data.get("etiquetes", [])
    )


    # ---------------------------------------------------------
    # DESCRIPCIÓ
    # ---------------------------------------------------------
    description = st.text_area(
        "Descripció escrita / detalls addicionals",
        max_chars=data.get("max_detalls", 500)
    )


    # ---------------------------------------------------------
    # FOTO
    # ---------------------------------------------------------
    photo = st.file_uploader(
        "Foto",
        type=[
            "jpg",
            "jpeg",
            "png"
        ]
    )


    st.divider()


    # =========================================================
    # 4. DADES DE CONTACTE
    # =========================================================
    st.subheader("4. Dades de contacte")


    # ---------------------------------------------------------
    # EMAIL
    # ---------------------------------------------------------
    contact_email = st.text_input(
        "Correu electrònic *"
    )

    contact_email_confirm = st.text_input(
        "Repeteix el correu electrònic *"
    )


   
    # ---------------------------------------------------------
    # TELÈFON
    # ---------------------------------------------------------

    paisos = {}

    for codi in phonenumbers.SUPPORTED_REGIONS:

        prefix = phonenumbers.country_code_for_region(codi)
        exemple = phonenumbers.example_number(codi)

        nom = (
            geocoder.country_name_for_number(exemple, "ca")
            if exemple else codi
        ) or codi

        paisos[codi] = f"{nom} (+{prefix})"

    # Espanya com a opció predeterminada
    opcions_paisos = ["ES"] + sorted(
        [c for c in paisos if c != "ES"],
        key=lambda c: paisos[c]
    )

    col_prefix, col_telefon = st.columns([1, 2])

    with col_prefix:

        pais_seleccionat = st.selectbox(
            "Prefix internacional *",
            opcions_paisos,
            format_func=lambda c: paisos[c],
            index=0
        )

    with col_telefon:

        contact_phone = st.text_input(
            "Número de telèfon *",
            placeholder="Introdueix el número de telèfon"
        )

    st.caption(
        "Introdueix el número de telèfon sense "
        "repetir el prefix internacional."
    )

    if contact_phone.strip():

        if not telefon_valid(
            contact_phone, pais_seleccionat
        ):

            st.error(
                "El número de telèfon introduït no és correcte. "
                "Comprova que no falti ni sobri cap dígit "
                "i que el prefix internacional sigui correcte."
            )


    # ---------------------------------------------------------
    # CONSENTIMENT
    # ---------------------------------------------------------
    consent = st.checkbox(
        "Autoritzo TMB a conservar les dades i "
        "contactar-me si es troba una coincidència. *"
    )


    # ---------------------------------------------------------
    # BOTÓ
    # ---------------------------------------------------------
    submitted = st.button(
        "Enviar sol·licitud",
        type="primary"
    )


    # =========================================================
    # ENVIAMENT
    # =========================================================
    if submitted:

        errors = []


        # =====================================================
        # VALIDACIÓ: DIA
        # =====================================================
        if loss_date is None:

            errors.append(
                "Cal indicar el dia de la pèrdua."
            )


        # =====================================================
        # VALIDACIÓ: TRANSPORT
        # =====================================================
        if not transport:

            errors.append(
                "Cal indicar el mitjà de transport."
            )


        # =====================================================
        # VALIDACIÓ: LÍNIES
        # =====================================================
        if transport == "Metro":

            if not metro_lines_selected:

                errors.append(
                    "Cal indicar almenys una línia de metro."
                )


        elif transport == "Bus":

            if not bus_lines_selected:

                errors.append(
                    "Cal indicar almenys una línia d'autobús."
                )


        elif transport == "Metro + Bus":

            if not metro_lines_selected:

                errors.append(
                    "Cal indicar una línia de metro."
                )

            if not bus_lines_selected:

                errors.append(
                    "Cal indicar una línia d'autobús."
                )


        # =====================================================
        # VALIDACIÓ: CATEGORIA
        # =====================================================
        if not category:

            errors.append(
                "Cal indicar una categoria."
            )


        # =====================================================
        # VALIDACIÓ: SUBCATEGORIA
        # =====================================================
        if not subcategory:

            errors.append(
                "Cal indicar una subcategoria."
            )


        # =====================================================
        # VALIDACIÓ: COLORS
        # =====================================================
        if not colors_selected:

            errors.append(
                "Cal indicar almenys un color."
            )


        # =====================================================
        # VALIDACIÓ: EMAIL
        # =====================================================
        email_1 = contact_email.strip()
        email_2 = contact_email_confirm.strip()


        if not email_1:

            errors.append(
                "Cal indicar un correu electrònic."
            )

        elif not email_valid(email_1):

            errors.append(
                "El correu electrònic no té un format vàlid."
            )


        if not email_2:

            errors.append(
                "Cal repetir el correu electrònic."
            )

        elif email_1.lower() != email_2.lower():

            errors.append(
                "Els dos correus electrònics no coincideixen."
            )


        
        # =====================================================
        # VALIDACIÓ: TELÈFON
        # =====================================================
        phone = contact_phone.strip()

        if not phone:

            errors.append(
                "Cal indicar un número de telèfon."
            )

        elif not telefon_valid(phone, pais_seleccionat):

            errors.append(
                "El número de telèfon no és correcte. "
                "Revisa els dígits i el prefix internacional "
                "a l'apartat de dades de contacte."
            )

        else:

            phone = formatar_telefon(
                phone, pais_seleccionat
            )



        # =====================================================
        # VALIDACIÓ: CONSENTIMENT
        # =====================================================
        if not consent:

            errors.append(
                "Cal autoritzar TMB a conservar les dades "
                "i contactar en cas de coincidència."
            )


        # =====================================================
        # SI HI HA ERRORS, ATUREM L'EXECUCIÓ
        # =====================================================
        if errors:

            st.error(
                "No s'ha pogut enviar la sol·licitud. "
                "Revisa els camps obligatoris:"
            )

            for error in errors:

                st.write(
                    f"• {error}"
                )

            # No genera tracking
            # No guarda res a Supabase
            return


        # =====================================================
        # PREPARACIÓ DE LES LÍNIES
        # =====================================================

        linies_canoniques = []


        # Afegim les línies de metro
       # linies_canoniques.extend(
        #    metro_lines_selected
        #)

        # Afegim les línies de metro sense el prefix METRO_
        linies_canoniques.extend([l.replace("METRO_", "") for l in metro_lines_selected]
        )
        
        # Afegim les línies de bus
        linies_canoniques.extend(
            [
                f"BUS_{l}"
                for l in bus_lines_selected
            ]
        )


        # =====================================================
        # TRACKING CODE
        # Només s'arriba aquí si tot és correcte
        # =====================================================
        tracking_code = str(
            secrets.randbelow(90_000_000)
            + 10_000_000
        )


        # =====================================================
        # REGISTRE QUE S'ENVIARÀ A SUPABASE
        # =====================================================
        registre = {

            "taking_code":
                tracking_code,

            "loss_date":
                loss_date.isoformat(),

            "transport":
                transport,

            "lines":
                linies_canoniques,

            "category":
                category,

            "subcategory":
                subcategory,

            "colors":
                colors_selected,

            "brand":
                brand.strip()
                if brand.strip()
                else None,

            "description":
                description.strip()
                if description.strip()
                else None,

            # La foto encara no s'envia a Storage
            "photo_url":
                None,

            "tags":
                tags,

            # Només guardem el primer email.
            # El segon serveix exclusivament per verificar-lo.
            "contact":
                email_1,

            "contact_phone":
                phone,

            "consent":
                consent,

            "status":
                "received"
        }


        # =====================================================
        # INSERT A SUPABASE
        # =====================================================
        try:

            supabase.table(
                "lost_requests"
            ).insert(
                registre
            ).execute()


            st.success(
                "Sol·licitud registrada correctament!"
            )


            st.info(
                f"El teu número de seguiment és: "
                f"**{tracking_code}**"
            )
            # Intentem enviar el correu de confirmació
            with st.spinner("Enviant correu de confirmació..."):
                correu_enviat = enviar_email_confirmacio(email_1, tracking_code, registre)

            if correu_enviat:
                st.success(f"S'ha enviat un correu de confirmació a **{email_1}** amb el número de seguiment. "
                f"*(Si no el trobes a la safata d'entrada, revisa la carpeta de correu brossa o Spam)*. Rebràs un correu electrònic automàticament quan trobem una coincidència amb el teu objecte.")

        except Exception as e:

            st.error(
                "No s'ha pogut guardar la sol·licitud."
            )

            st.write(e)
