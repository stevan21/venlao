import re
from urllib.parse import quote

from django.core.exceptions import ValidationError

PHONE_ERROR = "Numéro invalide. Indiquez l’indicatif du pays, par exemple +237 6 55 50 01 01."


def normalize_phone(raw):
    """Ramène un numéro saisi librement à ses chiffres avec indicatif (ex. 237655500101).

    Un numéro camerounais à 9 chiffres saisi sans indicatif reçoit +237.
    """
    digits = re.sub(r"\D", "", raw or "")
    if digits.startswith("00"):
        digits = digits[2:]
    if len(digits) == 9 and digits[0] in "62":
        digits = "237" + digits
    if not 10 <= len(digits) <= 15:
        raise ValidationError(PHONE_ERROR)
    return digits


def country_code_length(digits):
    if digits[0] in "17":
        return 1
    if digits[0] == "2" and digits[:2] not in ("20", "27"):
        return 3
    return 2


def format_phone(digits):
    """237655500101 -> +237 6 55 50 01 01"""
    if not digits:
        return ""
    n = country_code_length(digits)
    cc, rest = digits[:n], digits[n:]
    head = rest[0] + " " if len(rest) % 2 else ""
    rest = rest[len(rest) % 2:]
    pairs = " ".join(rest[i:i + 2] for i in range(0, len(rest), 2))
    return f"+{cc} {head}{pairs}".strip()


def whatsapp_url(digits, text=""):
    url = f"https://wa.me/{digits}"
    if text:
        url += "?text=" + quote(text)
    return url
