import re

from django.core.exceptions import ValidationError


RUT_FORMAT_ERROR = (
    "Formato de RUT inválido. Ingrese el RUT sin puntos y con guion. "
    "Ejemplo: 12345678-5."
)
RUT_CHECK_DIGIT_ERROR = "El dígito verificador del RUT no es válido."
RUT_REQUIRED_ERROR = "El RUT es obligatorio para alumnos."
RUT_DUPLICATE_ERROR = "El RUT ya está registrado."


def rut_check_digit(number):
    total = sum(
        int(digit) * factor
        for digit, factor in zip(reversed(number), (2, 3, 4, 5, 6, 7) * 2)
    )
    result = 11 - total % 11
    if result == 11:
        return "0"
    if result == 10:
        return "K"
    return str(result)


def normalize_rut(value, allow_dots=False):
    if value is None or not str(value).strip():
        return ""
    candidate = str(value).strip().upper()
    if allow_dots and "." in candidate:
        legacy_format = re.fullmatch(
            r"[0-9]{1,2}(?:\.[0-9]{3}){2}-[0-9K]",
            candidate,
        )
        if not legacy_format:
            raise ValidationError(RUT_FORMAT_ERROR, code="invalid_rut_format")
        candidate = candidate.replace(".", "")
    match = re.fullmatch(r"([0-9]{7,8})-([0-9K])", candidate)
    if not match:
        raise ValidationError(RUT_FORMAT_ERROR, code="invalid_rut_format")

    number, check_digit = match.groups()
    if rut_check_digit(number) != check_digit:
        raise ValidationError(RUT_CHECK_DIGIT_ERROR, code="invalid_rut_check_digit")
    return f"{number}-{check_digit}"


def validate_rut(value):
    if value:
        normalize_rut(value)


def rut_identity(value):
    """Return a comparison key for canonical and common legacy representations."""
    if not value:
        return None
    compact = re.sub(r"[.\-\s]", "", str(value)).upper()
    match = re.fullmatch(r"([0-9]{7,8})([0-9K])", compact)
    if not match:
        return None
    return "".join(match.groups())
