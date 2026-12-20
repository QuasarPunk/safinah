from decimal import Decimal

from fastapi import HTTPException

# dimension and factor in the smallest supported unit
UNITS = {
    "unit": ("count", 1),
    "g": ("mass", 1),
    "kg": ("mass", 1000),
    "mm": ("length", 1),
    "cm": ("length", 10),
    "m": ("length", 1000),
    "ml": ("volume", 1),
    "l": ("volume", 1000),
}


def canonical(unit):
    key = unit.strip().casefold()
    if key in ("unidad", "unidades", "ud", "uds", "pieza", "piezas", "units"):
        return "unit"
    return key if key in UNITS else unit.strip()


def validate_amount(quantity, unit):
    if not 0 <= quantity < 10**9 or quantity != quantity.quantize(Decimal(".000001")):
        raise ValueError("Cantidad fuera de rango o más de seis decimales")
    if canonical(unit) not in UNITS.keys() - {"unit"} and quantity % 1:
        raise ValueError("La unidad requiere cantidades enteras")


def convert(quantity, unit, target):
    source = canonical(unit or target)
    target = canonical(target)
    a, x = UNITS.get(source, (None, 1))
    b, y = UNITS.get(target, (None, 1))
    if source != target and (not a or a != b):
        raise HTTPException(422, "Unidades incompatibles")
    result = quantity * x / y
    try:
        validate_amount(quantity, source)
        validate_amount(result, target)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return result
