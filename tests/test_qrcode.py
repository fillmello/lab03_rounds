import io

import pytest
import zxingcpp
from PIL import Image

from src.service import qrcode_cupom

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def decode(png: bytes) -> str:
    results = zxingcpp.read_barcodes(Image.open(io.BytesIO(png)))
    assert len(results) == 1, "a imagem deve conter exatamente um QR Code legível"
    assert results[0].format == zxingcpp.BarcodeFormat.QRCode
    return results[0].text


def test_qrcode_e_um_png_que_codifica_exatamente_o_codigo_do_cupom():
    png = qrcode_cupom.gerar_png("ABCDE-23456")

    assert png.startswith(PNG_SIGNATURE)
    assert decode(png) == "ABCDE-23456"


def test_qrcode_rejeita_codigo_vazio():
    with pytest.raises(ValueError):
        qrcode_cupom.gerar_png("  ")
