import io

import qrcode
from qrcode.image.pure import PyPNGImage


def gerar_png(codigo: str) -> bytes:
    """Gera o QR Code (PNG) do cupom.

    O conteúdo é exatamente o código textual do cupom, o mesmo enviado à empresa
    parceira, para que a conferência presencial funcione digitando ou escaneando.
    """
    if not codigo or not codigo.strip():
        raise ValueError("O código do cupom é obrigatório para gerar o QR Code.")
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=4)
    qr.add_data(codigo)
    qr.make(fit=True)
    buffer = io.BytesIO()
    qr.make_image(image_factory=PyPNGImage).save(buffer)
    return buffer.getvalue()
