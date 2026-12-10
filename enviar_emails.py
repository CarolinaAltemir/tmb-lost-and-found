import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import streamlit as st
from supabase import Client, create_client


@st.cache_resource
def init_supabase() -> Client:
    url = st.secrets["SUPABASE_URL"].strip().rstrip("/")
    if "/rest/v1" in url:
        url = url.split("/rest/v1")[0]
    key = st.secrets["SUPABASE_KEY"].strip()
    return create_client(url, key)


def enviar_email_estat(destinatari_email: str, tracking_code: str, estat: int) -> bool:
    """
    Envia un correu electrònic a l'usuari segons el valor de 'match':
      - 1: Match trobat a la base de dades
      - 2: En transport cap a La Sagrada Família
      - 3: Ha arribat a La Sagrada Família
      - 4: Objecte retornat al propietari
    """
    if estat not in (1, 2, 3, 4) or not destinatari_email:
        return False

    sender_email = st.secrets.get("SMTP_EMAIL", "")
    sender_password = st.secrets.get("SMTP_PASSWORD", "")

    if not sender_email or not sender_password:
        return False

    plantilles = {
        1: {
            "assumpte": f"TMB - Hem trobat el teu objecte ({tracking_code})",
            "titol": "Coincidència trobada!",
            "cos": (
                "Bones notícies! Hem trobat un objecte a la nostra base de dades "
                "que coincideix amb la descripció de la teva sol·licitud."
            ),
            "peu": "En breu iniciarem el seu trasllat cap al punt d'atenció de La Sagrada Família. T'avisarem quan estigui en camí."
        },
        2: {
            "assumpte": f"TMB - El teu objecte està en transport cap a La Sagrada Família ({tracking_code})",
            "titol": "Objecte en transport",
            "cos": (
                "El teu objecte ja està en transport cap a l'oficina d'atenció al client "
                "de l'estació de metro de <strong>La Sagrada Família</strong>."
            ),
            "peu": "Rebràs un altre correu electrònic tan bon punt arribi a l'estació perquè el puguis venir a recollir."
        },
        3: {
            "assumpte": f"TMB - El teu objecte ja ha arribat a La Sagrada Família ({tracking_code})",
            "titol": "Objecte disponible a La Sagrada Família",
            "cos": (
                "El teu objecte ja ha arribat a l'estació de metro de "
                "<strong>La Sagrada Família</strong> i ja el pots passar a recollir."
            ),
            "peu": "Recorda portar el teu document d'identitat i facilitar el teu número de seguiment al personal de TMB."
        },
        4: {
            "assumpte": f"TMB - Objecte retornat ({tracking_code})",
            "titol": "Objecte entregat correctament",
            "cos": (
                "Et confirmem que el teu objecte ja ha estat retornat correctament "
                "i la teva sol·licitud ha quedat tancada."
            ),
            "peu": "Gràcies per utilitzar el servei d'Objectes Perduts de TMB."
        }
    }

    dades = plantilles[estat]
    app_url = "https://tmb-lost-and-found-b2tajzh2jib3hzdg8t8hsc.streamlit.app"

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = dades["assumpte"]
        msg["From"] = f"TMB Objectes Perduts <{sender_email}>"
        msg["To"] = destinatari_email

        html_content = f"""
        <html>
          <body style="font-family: Arial, sans-serif; color: #333333; line-height: 1.6;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #e0e0e0; border-radius: 8px;">
              <h2 style="color: #d32f2f;">TMB - {dades['titol']}</h2>
              <p>Hola,</p>
              <p>{dades['cos']}</p>
              <div style="background-color: #f9f9f9; padding: 15px; border-left: 4px solid #d32f2f; margin: 20px 0;">
                <p style="margin: 0; font-size: 13px; color: #666666;">Codi de seguiment:</p>
                <h3 style="margin: 4px 0 8px 0; color: #111111; font-size: 20px;">{tracking_code}</h3>
                <p style="margin: 0; font-size: 14px; color: #444444;">{dades['peu']}</p>
              </div>
              <p style="text-align: center; margin: 25px 0;">
                <a href="{app_url}" style="background-color: #d32f2f; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px; font-weight: bold; display: inline-block;">
                  Veure estat del seguiment
                </a>
              </p>
            </div>
          </body>
        </html>
        """
        msg.attach(MIMEText(html_content, "html"))

        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, destinatari_email, msg.as_string())
        server.quit()
        return True

    except Exception as e:
        print(f"Error enviant correu a {destinatari_email}: {e}")
        return False


def processar_notificacions_pendents() -> int:
    """
    Revisa la taula 'lost_requests' i envia un correu a totes les sol·licituds
    on 'match' sigui 1, 2, 3 o 4 i sigui superior a 'last_notified_match'.
    Retorna el nombre de correus enviats.
    """
    supabase = init_supabase()
    enviats = 0

    try:
        res = (
            supabase.table("lost_requests")
            .select("id, taking_code, contact, match, last_notified_match")
            .in_("match", [1, 2, 3, 4])
            .execute()
        )

        for fila in (res.data or []):
            estat_actual = int(fila.get("match") or 0)
            ultim_notificat = int(fila.get("last_notified_match") or 0)
            email_usuari = (fila.get("contact") or "").strip()
            tracking_code = fila.get("taking_code") or ""

            if estat_actual in (1, 2, 3, 4) and estat_actual > ultim_notificat and email_usuari:
                if enviar_email_estat(email_usuari, tracking_code, estat_actual):
                    supabase.table("lost_requests").update(
                        {"last_notified_match": estat_actual}
                    ).eq("id", fila["id"]).execute()
                    enviats += 1

    except Exception as e:
        print(f"Error processant notificacions pendents: {e}")

    return enviats
