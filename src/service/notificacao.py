import logging
import smtplib
from email.message import EmailMessage
from email.utils import make_msgid
from html import escape

from src.service import qrcode_cupom
from src.settings import settings

logger = logging.getLogger("moeda.email")


def _message(to: str, subject: str, body: str) -> EmailMessage:
    message = EmailMessage()
    message["From"] = settings.mail_from
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    return message


def moeda_recebida(to: str, aluno: str, professor: str, quantidade: int, motivo: str) -> EmailMessage:
    return _message(
        to,
        f"Você recebeu {quantidade} moedas",
        f"Olá, {aluno}!\n\nO professor {professor} enviou {quantidade} moedas para você.\n"
        f"Motivo: {motivo}\n",
    )


def moeda_enviada(to: str, professor: str, aluno: str, quantidade: int, motivo: str) -> EmailMessage:
    return _message(
        to,
        f"Envio de {quantidade} moedas confirmado",
        f"Olá, {professor}!\n\nSeu envio de {quantidade} moedas para o aluno {aluno} foi confirmado.\n"
        f"Motivo: {motivo}\n",
    )


def cupom_aluno(to: str, aluno: str, vantagem: str, empresa: str, codigo: str) -> EmailMessage:
    message = _message(
        to,
        f"Cupom: {vantagem}",
        f"Olá, {aluno}!\n\nSua troca de \"{vantagem}\" ({empresa}) foi confirmada.\n"
        f"Apresente o código abaixo (ou o QR Code anexo) na troca presencial:\n\n{codigo}\n",
    )
    qr_png = qrcode_cupom.gerar_png(codigo)
    cid = make_msgid(domain="moeda.local")
    message.add_alternative(
        f"""<p>Olá, {escape(aluno)}!</p>
<p>Sua troca de "{escape(vantagem)}" ({escape(empresa)}) foi confirmada.</p>
<p>Apresente o código ou o QR Code abaixo na troca presencial:</p>
<p style="font-size:20px;font-weight:bold;letter-spacing:2px">{escape(codigo)}</p>
<p><img src="cid:{cid[1:-1]}" alt="QR Code do cupom {escape(codigo)}" width="240" height="240"></p>
""",
        subtype="html",
    )
    # Imagem no corpo do HTML e também como anexo, para clientes que bloqueiam imagens embutidas.
    message.get_body(("html",)).add_related(qr_png, "image", "png", cid=cid)
    message.add_attachment(qr_png, maintype="image", subtype="png", filename=f"cupom-{codigo}.png")
    return message


def cupom_parceiro(to: str, empresa: str, vantagem: str, aluno: str, codigo: str) -> EmailMessage:
    return _message(
        to,
        f"Nova troca: {vantagem}",
        f"Olá, {empresa}!\n\n{aluno} trocou moedas por \"{vantagem}\".\n"
        f"Confira o código apresentado na troca presencial:\n\n{codigo}\n",
    )


def send_email(message: EmailMessage) -> None:
    """Envia por SMTP; sem MAIL_HOST apenas registra no log. Nunca propaga erro (roda em background)."""
    if not settings.mail_host:
        attachments = [part.get_filename() for part in message.iter_attachments()]
        logger.info("E-mail (MAIL_HOST não configurado)\nPara: %s\nAssunto: %s\n%s\nAnexos: %s",
                    message["To"], message["Subject"], message.get_body(("plain",)).get_content(),
                    ", ".join(attachments) or "nenhum")
        return
    try:
        with smtplib.SMTP(settings.mail_host, settings.mail_port, timeout=10) as smtp:
            smtp.starttls()
            if settings.mail_user:
                smtp.login(settings.mail_user, settings.mail_password)
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException):
        logger.exception("Falha ao enviar e-mail para %s", message["To"])
