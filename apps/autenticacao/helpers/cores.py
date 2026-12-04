"""Cores da aparência: formato `#RRGGBB` e contraste com o branco (WCAG 2.2)."""

import re

CONTRASTE_MINIMO = 4.5
_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


def eh_hex(valor):
    return isinstance(valor, str) and bool(_HEX.match(valor))


def _canal(valor):
    c = valor / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminancia(cor):
    r, g, b = (int(cor[i : i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * _canal(r) + 0.7152 * _canal(g) + 0.0722 * _canal(b)


def contraste_com_branco(cor):
    return 1.05 / (luminancia(cor) + 0.05)
