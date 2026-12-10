"""Kody przypisanych klawiszy Echo (dyktowanie i skróty): kod wirtualny Windows plus flaga strony klawiatury.

Klawisze nawigacji mają bliźniaki na numpadzie (Delete i Num Del, Insert i Num 0, strzałki i Num 4/6, Clear i Num 5):
ten sam kod wirtualny, różnią się flagą „rozszerzony” (osobne klawisze ją mają, numpad w trybie strzałek nie).
Przypisany kod to vk, a dla takich klawiszy dodatkowo EXTENDED_ONLY albo NUMPAD_ONLY. Kod bez flagi (config.json
sprzed tej zmiany) pasuje do obu; NO_KEY (0) = nic nie przypisano.
"""
import ctypes
from ctypes import wintypes

from .wincom import user32

NO_KEY = 0
EXTENDED_ONLY = 0x100
NUMPAD_ONLY = 0x200
VK_MASK = 0xFF
# Klawisze z bliźniakiem na numpadzie: Clear, PgUp, PgDn, End, Home, strzałki, Insert, Delete.
TWIN_KEYS = {0x0C, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E}
# Klawisze modyfikatorów: nigdy ich nie zatrzymujemy, żeby skróty z nimi działały normalnie.
MODIFIER_KEYS = {0x10, 0x11, 0x12, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5}
# Ogólny modyfikator (np. Shift) pasuje do lewego i prawego.
GENERIC_KEYS = {0x10: (0xA0, 0xA1), 0x11: (0xA2, 0xA3), 0x12: (0xA4, 0xA5)}
# Klawisze, których nie można przypisać (pisanie i podstawowa obsługa).
FORBIDDEN_KEYS = (
    {0x08, 0x09, 0x0D, 0x1B, 0x20, 0x5B, 0x5C, 0x5D}
    | set(range(0x30, 0x3A))
    | set(range(0x41, 0x5B))
)

MAPVK_VK_TO_VSC = 0
MAPVK_VK_TO_VSC_EX = 4
user32.GetKeyNameTextW.argtypes = (wintypes.LONG, wintypes.LPWSTR, ctypes.c_int)
user32.MapVirtualKeyW.argtypes = (wintypes.UINT, wintypes.UINT)


def keyCode(vk, isExtended):
    """Kod do zapisania dla naciśniętego klawisza: klawisz z bliźniakiem dostaje flagę swojej strony klawiatury."""
    if vk in TWIN_KEYS:
        return vk | (EXTENDED_ONLY if isExtended else NUMPAD_ONLY)
    return vk


def keyMatches(vk, isExtended, assigned):
    """Czy naciśnięty klawisz to przypisany (ogólny Shift/Ctrl/Alt pasuje do lewego i prawego)."""
    if not assigned:
        return False
    if assigned & EXTENDED_ONLY and not isExtended:
        return False
    if assigned & NUMPAD_ONLY and isExtended:
        return False
    base = assigned & VK_MASK
    return vk == base or vk in GENERIC_KEYS.get(base, ())


def keysOverlap(first, second):
    """Czy jakieś jedno naciśnięcie pasuje do obu kodów (np. ogólny Shift i prawy Shift, Insert bez flagi i Num 0)."""
    if not first or not second:
        return False
    base = first & VK_MASK
    presses = [(vk, isExtended) for vk in (base, *GENERIC_KEYS.get(base, ())) for isExtended in (False, True)]
    return any(keyMatches(vk, isExtended, first) and keyMatches(vk, isExtended, second) for vk, isExtended in presses)


def keyName(code):
    """Nazwa klawisza w języku Windows (np. „Right Ctrl”, „Num 4”); pusty tekst, gdy nic nie przypisano."""
    if not code:
        return ""
    vk = code & VK_MASK
    if code & (EXTENDED_ONLY | NUMPAD_ONLY):
        # Strona klawiatury podana wprost: zwykły kod skanowania (numpad) albo z bitem „rozszerzony”.
        scanCode = user32.MapVirtualKeyW(vk, MAPVK_VK_TO_VSC) & 0xFF
        lParam = (scanCode << 16) | ((1 << 24) if code & EXTENDED_ONLY else 0)
    else:
        scanCode = user32.MapVirtualKeyW(vk, MAPVK_VK_TO_VSC_EX)
        lParam = ((scanCode & 0xFF) << 16) | ((1 << 24) if scanCode & 0xFF00 else 0)
    buffer = ctypes.create_unicode_buffer(64)
    if user32.GetKeyNameTextW(lParam, buffer, len(buffer)) > 0:
        return buffer.value
    return f"0x{vk:02X}"
