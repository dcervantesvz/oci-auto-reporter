#!/usr/bin/env python3
import smtplib
from email.message import EmailMessage
from typing import List, Optional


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
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject
    msg.set_content(body)

    if attachment_path:
        with open(attachment_path, "rb") as f:
            data = f.read()
        msg.add_attachment(
            data,
            maintype="application",
            subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=attachment_path.split("/")[-1],
        )

    with smtplib.SMTP(smtp_host, smtp_port) as smtp:
        smtp.starttls()
        if smtp_user and smtp_password:
            smtp.login(smtp_user, smtp_password)
        smtp.send_message(msg)
