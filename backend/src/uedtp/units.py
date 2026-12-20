"""Explicit affine conversions; uncertainty scales never receive offsets."""

import math

_UNITS = {
    "K": ("temperature", 1.0, 0.0),
    "degC": ("temperature", 1.0, 273.15),
    "C": ("temperature", 1.0, 273.15),
    "°C": ("temperature", 1.0, 273.15),
    "m": ("length", 1.0, 0.0),
    "cm": ("length", 0.01, 0.0),
    "mm": ("length", 0.001, 0.0),
    "m/s": ("velocity", 1.0, 0.0),
    "V": ("voltage", 1.0, 0.0),
    "mV": ("voltage", 0.001, 0.0),
}


def _conversion(value: float, source: str, target: str, uncertainty: bool) -> float:
    if not math.isfinite(value) or source not in _UNITS or target not in _UNITS:
        raise ValueError("unsupported unit or non-finite value")
    a, b = _UNITS[source], _UNITS[target]
    if a[0] != b[0]:
        raise ValueError("incompatible physical units")
    if uncertainty and value < 0:
        raise ValueError("uncertainty must be nonnegative")
    result = value * a[1] / b[1] if uncertainty else (value * a[1] + a[2] - b[2]) / b[1]
    if not math.isfinite(result):
        raise ValueError("conversion overflow")
    return result


def convert(value: float, source: str, target: str) -> float:
    return _conversion(value, source, target, False)


def convert_uncertainty(value: float, source: str, target: str) -> float:
    return _conversion(value, source, target, True)
