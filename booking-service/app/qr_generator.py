"""Identifier and QR code generation.

The QR code contains ONLY the ticket identifier (e.g. TICKET-8F32A91C): never passenger data.
The identifier alone proves nothing - the validation service always checks the database.
"""
import io
import secrets

import qrcode


def new_ticket_id() -> str:
    return "TICKET-" + secrets.token_hex(4).upper()        # 8 random hex characters


def new_booking_ref() -> str:
    return "BK-" + secrets.token_hex(4).upper()


def make_qr_png(ticket_id: str) -> bytes:
    qr = qrcode.QRCode(box_size=8, border=3, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(ticket_id)
    qr.make(fit=True)
    buffer = io.BytesIO()
    qr.make_image(fill_color="black", back_color="white").save(buffer, format="PNG")
    return buffer.getvalue()
