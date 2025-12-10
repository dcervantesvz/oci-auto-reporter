#!/usr/bin/env python3
import smtplib
import mimetypes
from email.message import EmailMessage
from typing import List, Optional
from core.logger import get_logger

logger = get_logger(__name__)


# ------------------ FUNCIÓN PARA ENVIAR CORREO ------------------
def send_email(
    smtp_host: str,
    smtp_port: int,
    smtp_user: str,
    smtp_password: str,
    sender: str,
    recipients: List[str],
    subject: str,
    body: str,
    attachment_path: Optional[str] = None,
) -> None:
    """
    Envía un correo electrónico con opcional adjunto.

    Args:
        smtp_host: Servidor SMTP.
        smtp_port: Puerto SMTP.
        smtp_user: Usuario SMTP (descifrado).
        smtp_password: Contraseña SMTP (descifrada).
        sender: Dirección del remitente.
        recipients: Lista de destinatarios.
        subject: Asunto del correo.
        body: Texto del correo.
        attachment_path: Ruta del archivo adjunto (opcional).
    """
    if not recipients:
        raise ValueError("No se especificaron destinatarios para el correo")

    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject
    msg.set_content(body)

    # ------------------ ADJUNTOS ------------------
    if attachment_path:
        try:
            with open(attachment_path, "rb") as f:
                data = f.read()
            ctype, encoding = mimetypes.guess_type(attachment_path)
            maintype, subtype = ctype.split("/", 1) if ctype else ("application", "octet-stream")
            msg.add_attachment(data, maintype=maintype, subtype=subtype, filename=attachment_path.split("/")[-1])
        except Exception as e:
            logger.error(f"Error leyendo adjunto {attachment_path}: {e}")
            raise

    # ------------------ ENVÍO ------------------
    try:
        if smtp_port == 465:
            # Conexión SSL directa
            with smtplib.SMTP_SSL(smtp_host, smtp_port) as smtp:
                if smtp_user and smtp_password:
                    smtp.login(smtp_user, smtp_password)
                smtp.send_message(msg)
        else:
            # STARTTLS (ej. puerto 587)
            with smtplib.SMTP(smtp_host, smtp_port) as smtp:
                smtp.starttls()
                if smtp_user and smtp_password:
                    smtp.login(smtp_user, smtp_password)
                smtp.send_message(msg)

        logger.info("Correo enviado correctamente.")
    except Exception as e:
        logger.error(f"Error enviando correo: {e}")
        raise
