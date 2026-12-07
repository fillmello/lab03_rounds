import io
import logging

import pytest
import zxingcpp
from PIL import Image

from src.service import notificacao, qrcode_cupom
from tests.conftest import login
from tests.test_moedas import SEND, advantage

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def decode(png: bytes) -> str:
    results = zxingcpp.read_barcodes(Image.open(io.BytesIO(png)))
    assert len(results) == 1, "a imagem deve conter exatamente um QR Code legível"
    assert results[0].format == zxingcpp.BarcodeFormat.QRCode
    return results[0].text


def qr_attachments(message):
    return [part for part in message.iter_attachments() if part.get_content_type() == "image/png"]


def test_qrcode_e_um_png_que_codifica_exatamente_o_codigo_do_cupom():
    png = qrcode_cupom.gerar_png("ABCDE-23456")

    assert png.startswith(PNG_SIGNATURE)
    assert decode(png) == "ABCDE-23456"


def test_qrcode_rejeita_codigo_vazio():
    with pytest.raises(ValueError):
        qrcode_cupom.gerar_png("  ")


def test_email_do_cupom_anexa_o_qrcode_do_mesmo_codigo():
    message = notificacao.cupom_aluno("a@mail.com", "Ana", "Cinema", "Empresa X", "ABCDE-23456")

    assert "ABCDE-23456" in message.get_body(("plain",)).get_content()
    attachments = qr_attachments(message)
    assert [part.get_filename() for part in attachments] == ["cupom-ABCDE-23456.png"]
    assert decode(attachments[0].get_content()) == "ABCDE-23456"


def test_email_do_cupom_mostra_o_qrcode_no_corpo_html():
    message = notificacao.cupom_aluno("a@mail.com", "Ana", "Cinema", "Empresa X", "ABCDE-23456")

    html = message.get_body(("html",))
    assert "ABCDE-23456" in html.get_content()
    assert 'src="cid:' in html.get_content()
    related = next(part for part in message.walk() if part.get_content_type() == "multipart/related")
    inline = [part for part in related.iter_parts() if part.get_content_type() == "image/png"]
    assert len(inline) == 1 and decode(inline[0].get_content()) == "ABCDE-23456"


def test_resgate_envia_ao_aluno_o_qrcode_do_codigo_e_ao_parceiro_o_mesmo_codigo(
    client, outbox, make_student, make_professor, make_company
):
    student, professor, company = make_student(), make_professor(), make_company()
    item = advantage(client, company, cost=50)
    login(client, professor)
    client.post(SEND, json={"aluno_id": student["id"], "quantidade": 80, "motivo": "x"})
    client.post("/api/logout")
    outbox.clear()

    login(client, student)
    code = client.post(f"/api/vantagens/{item['id']}/resgatar").json()["codigo"]

    to_student = next(m for m in outbox if m["To"] == student["email"])
    to_company = next(m for m in outbox if m["To"] == company["email"])
    assert decode(qr_attachments(to_student)[0].get_content()) == code
    assert code in to_company.get_body(("plain",)).get_content()


def test_sem_mail_host_o_cupom_com_qrcode_vai_para_o_log(monkeypatch, caplog):
    monkeypatch.setattr(notificacao.settings, "mail_host", "")
    message = notificacao.cupom_aluno("a@mail.com", "Ana", "Cinema", "Empresa X", "ABCDE-23456")

    with caplog.at_level(logging.INFO, logger="moeda.email"):
        notificacao.send_email(message)

    assert "ABCDE-23456" in caplog.text
    assert "cupom-ABCDE-23456.png" in caplog.text
