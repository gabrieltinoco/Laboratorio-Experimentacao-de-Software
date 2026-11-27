import hashlib
from datetime import date, datetime
from math import isnan, ulp
from decimal import Decimal, ROUND_HALF_UP


def _normalize(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, float):
        if isnan(value):
            return "NaN"
        decimal_value = Decimal(str(value))
        epsilon = Decimal(str(ulp(value) * 2))
        adjusted = decimal_value + epsilon if value >= 0 else decimal_value - epsilon
        return float(adjusted.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    if isinstance(value, Decimal):
        return float(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    if isinstance(value, str):
        try:
            if value.strip() and "." in value:
                numeric = float(value)
                return _normalize(numeric)
        except ValueError:
            pass
    return value


def result_hash(rows: list[tuple]) -> str:
    normalized = sorted(repr(tuple(_normalize(value) for value in row)) for row in rows)
    payload = repr(normalized).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:16]
