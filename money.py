from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

CENT = Decimal("0.01")


def decimal_value(value, *, optional=False):
    text = str(value).strip()
    if not text and optional:
        return Decimal("0")
    if "," in text:
        text = text.replace(".", "").replace(",", ".")
    try:
        result = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError("Introduce un número válido.") from exc
    if not result.is_finite():
        raise ValueError("Introduce un número finito.")
    return result


def cents(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def line_amount(quantity, price, discount):
    if quantity <= 0 or price <= 0:
        raise ValueError("La cantidad y el precio deben ser positivos.")
    if not 0 <= discount <= 100:
        raise ValueError("El descuento debe estar entre 0 y 100.")
    return cents(quantity * price * (1 - discount / 100))


def totals(subtotal, vat):
    base = cents(subtotal)
    tax = cents(base * vat / 100)
    return tax, base + tax


def stored_tax(subtotal, total):
    return cents(Decimal(str(total)) - Decimal(str(subtotal)))
