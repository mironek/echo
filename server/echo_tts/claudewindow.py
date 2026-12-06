"""Sterowanie polem wiadomości w oknie aplikacji Claude (tylko Windows) przez UI Automation.

Aplikacja nie ma skrótu do dyktowania, ale jej przycisk „Press and hold to record” jest widoczny w drzewie
dostępności. Serwer wciska go komunikatem okna (bez ruszania kursora), czyta pole „Prompt” i wysyła wiadomość.
Obiekt tej klasy używamy w jednym wątku (COM jest inicjowany w nim).
"""
import ctypes
import time
from ctypes import wintypes

from .wincom import (
    GA_ROOT,
    Guid,
    callMethod,
    createInstance,
    getObject,
    initCom,
    makeGuid,
    oleaut32,
    processFileName,
    queryInterface,
    release,
    user32,
    windowProcessId,
)

# Nazwy przycisku dyktowania w drzewie dostępności (interfejs aplikacji po angielsku).
MIC_BUTTON_NAMES = ("Press and hold to record",)
# Nazwy tego przycisku w trakcie nagrywania.
STOP_DICTATION_NAMES = ("Stop dictation",)
# Nazwa pola wpisywania wiadomości.
PROMPT_NAMES = ("Prompt",)
# Nazwy przycisku wysyłania (gdy żadnego nie ma, wysyłamy klawiszem Enter).
SEND_BUTTON_NAMES = ("Send", "Send message", "Submit")
# Program okna Claude.
CLAUDE_PROCESS_NAME = "claude.exe"
# Klasa okna treści Chromium (przyjmuje kliknięcia także wtedy, gdy okno Claude jest zasłonięte).
RENDER_WIDGET_CLASS = "Chrome_RenderWidgetHostHWND"
# Po tylu sekundach drugie szukanie (Chromium włącza drzewo dostępności dopiero po pierwszym pytaniu).
FIRST_SEARCH_RETRY_SECONDS = 0.3

CLSID_CUI_AUTOMATION = makeGuid("FF48DBA4-60EF-4201-AA87-54103EEF594E")
IID_UI_AUTOMATION = makeGuid("30CBE57D-D9D0-452A-AB13-7AC5AC4825EE")
IID_INVOKE_PATTERN = makeGuid("FB377FBE-8EA6-46D5-9C73-6499642D3059")

# Numery metod w tablicach wirtualnych interfejsów UI Automation.
ELEMENT_FROM_HANDLE = 6  # IUIAutomation
CREATE_PROPERTY_CONDITION = 23  # IUIAutomation
SET_FOCUS = 3  # IUIAutomationElement
FIND_FIRST = 5
GET_CURRENT_PROPERTY_VALUE = 10
GET_CURRENT_PATTERN = 16
GET_CURRENT_IS_OFFSCREEN = 38
GET_CURRENT_BOUNDING_RECTANGLE = 43
INVOKE = 3  # IUIAutomationInvokePattern

TREE_SCOPE_DESCENDANTS = 4
UIA_NAME_PROPERTY_ID = 30005
UIA_VALUE_VALUE_PROPERTY_ID = 30045
UIA_INVOKE_PATTERN_ID = 10000
VT_BSTR = 8

WM_MOUSEMOVE, WM_LBUTTONDOWN, WM_LBUTTONUP = 0x0200, 0x0201, 0x0202
WM_KEYDOWN, WM_KEYUP, WM_CHAR = 0x0100, 0x0101, 0x0102
MK_LBUTTON = 1
VK_RETURN = 0x0D
# Parametry komunikatów Enter: kod skanowania 0x1C, dla puszczenia bity poprzedniego stanu i przejścia.
ENTER_DOWN_PARAM = 0x001C0001
ENTER_UP_PARAM = 0xC01C0001

EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32.EnumWindows.argtypes = (EnumWindowsProc, wintypes.LPARAM)
user32.EnumChildWindows.argtypes = (wintypes.HWND, EnumWindowsProc, wintypes.LPARAM)
user32.IsWindowVisible.argtypes = (wintypes.HWND,)
user32.IsIconic.argtypes = (wintypes.HWND,)
user32.GetClassNameW.argtypes = (wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)

oleaut32.SysAllocString.restype = ctypes.c_void_p
oleaut32.SysAllocString.argtypes = (ctypes.c_wchar_p,)
oleaut32.SysFreeString.argtypes = (ctypes.c_void_p,)


class Variant(ctypes.Structure):
    """VARIANT (64-bit): typ i wartość; używamy tylko tekstu (BSTR)."""

    _fields_ = [
        ("vt", ctypes.c_ushort),
        ("reserved1", ctypes.c_ushort),
        ("reserved2", ctypes.c_ushort),
        ("reserved3", ctypes.c_ushort),
        ("value", ctypes.c_void_p),
        ("extra", ctypes.c_void_p),
    ]


oleaut32.VariantClear.argtypes = (ctypes.POINTER(Variant),)


def foregroundClaudeWindow():
    """Główne okno aplikacji Claude, jeśli jest teraz na wierzchu; inaczej None."""
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return None
    root = user32.GetAncestor(hwnd, GA_ROOT) or hwnd
    return root if processFileName(windowProcessId(root)) == CLAUDE_PROCESS_NAME else None


def backgroundClaudeWindow():
    """Główne okno aplikacji Claude widoczne na ekranie (także zasłonięte, nie zminimalizowane) albo None."""
    found = []

    def visit(hwnd, _):
        if user32.IsWindowVisible(hwnd) and not user32.IsIconic(hwnd) \
                and processFileName(windowProcessId(hwnd)) == CLAUDE_PROCESS_NAME:
            found.append(hwnd)
            return False
        return True

    user32.EnumWindows(EnumWindowsProc(visit), 0)
    return found[0] if found else None


def renderWidget(hwnd):
    """Okno treści Chromium (Chrome_RenderWidgetHostHWND) w oknie Claude: cel kliknięć, gdy przycisk jest zasłonięty."""
    found = []

    def visit(child, _):
        name = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(child, name, 64)
        if name.value == RENDER_WIDGET_CLASS and user32.IsWindowVisible(child):
            found.append(child)
            return False
        return True

    user32.EnumChildWindows(hwnd, EnumWindowsProc(visit), 0)
    return found[0] if found else None


def makeLParam(x, y):
    """Współrzędne punktu w parametrze komunikatu myszy."""
    return ((y & 0xFFFF) << 16) | (x & 0xFFFF)


class ClaudeWindow:
    """Przycisk dyktowania i pole wiadomości jednego okna Claude (w wątku, który stworzył obiekt)."""

    def __init__(self):
        """Tworzy klienta UI Automation w bieżącym wątku."""
        initCom()
        self.automation = createInstance(CLSID_CUI_AUTOMATION, IID_UI_AUTOMATION)
        # Okno i punkt wciśniętego przycisku dyktowania (do puszczenia, nawet gdy na wierzchu jest już inne okno).
        self.pressedTarget = None

    # region Elementy

    def findByName(self, hwnd, names):
        """Pierwszy element okna o jednej z nazw (wskaźnik do zwolnienia przez release) albo None."""
        if not self.automation or not hwnd:
            return None
        window = getObject(self.automation, ELEMENT_FROM_HANDLE, (ctypes.c_void_p,), hwnd)
        if not window:
            return None
        try:
            for name in names:
                element = self.findInWindow(window, name)
                if element:
                    return element
        finally:
            release(window)
        return None

    def findInWindow(self, window, name):
        """Element o danej nazwie wśród potomków okna albo None."""
        bstr = oleaut32.SysAllocString(name)
        variant = Variant(vt=VT_BSTR, value=bstr)
        try:
            condition = getObject(
                self.automation, CREATE_PROPERTY_CONDITION, (ctypes.c_int, Variant), UIA_NAME_PROPERTY_ID, variant
            )
        finally:
            oleaut32.SysFreeString(bstr)
        if not condition:
            return None
        try:
            return getObject(window, FIND_FIRST, (ctypes.c_int, ctypes.c_void_p), TREE_SCOPE_DESCENDANTS, condition)
        finally:
            release(condition)

    def findWithRetry(self, hwnd, names):
        """Jak findByName, z jedną powtórką (pierwsze pytanie budzi drzewo dostępności Chromium)."""
        element = self.findByName(hwnd, names)
        if not element:
            time.sleep(FIRST_SEARCH_RETRY_SECONDS)
            element = self.findByName(hwnd, names)
        return element

    def visibleCenter(self, element):
        """Środek widocznego elementu na ekranie (x, y) albo None, gdy jest poza ekranem."""
        isOffscreen = wintypes.BOOL()
        if callMethod(element, GET_CURRENT_IS_OFFSCREEN, (ctypes.POINTER(wintypes.BOOL),), ctypes.byref(isOffscreen)) != 0:
            return None
        rect = wintypes.RECT()
        if callMethod(element, GET_CURRENT_BOUNDING_RECTANGLE, (ctypes.POINTER(wintypes.RECT),), ctypes.byref(rect)) != 0:
            return None
        if isOffscreen.value or rect.right <= rect.left or rect.bottom <= rect.top:
            return None
        return (rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2

    # endregion

    # region Dyktowanie

    def micCenter(self, hwnd):
        """Środek widocznego przycisku dyktowania w oknie (czy jesteśmy w czacie z polem wiadomości) albo None."""
        element = self.findWithRetry(hwnd, MIC_BUTTON_NAMES)
        if not element:
            return None
        try:
            return self.visibleCenter(element)
        finally:
            release(element)

    def clickAt(self, target, center):
        """Klika (wciśnij i puść) w punkt ekranu komunikatami do okna target, bez ruszania kursora."""
        point = wintypes.POINT(*center)
        user32.ScreenToClient(target, ctypes.byref(point))
        lParam = makeLParam(point.x, point.y)
        user32.PostMessageW(target, WM_MOUSEMOVE, 0, lParam)
        user32.PostMessageW(target, WM_LBUTTONDOWN, MK_LBUTTON, lParam)
        user32.PostMessageW(target, WM_LBUTTONUP, 0, lParam)

    def visibleTarget(self, hwnd, center):
        """Okno pod punktem ekranu, jeśli należy do Claude (przycisk nie jest zasłonięty) albo None."""
        target = user32.WindowFromPoint(wintypes.POINT(*center))
        return target if target and windowProcessId(target) == windowProcessId(hwnd) else None

    def pressMic(self, hwnd, allowCovered=False):
        """Włącza dyktowanie kliknięciem w przycisk mikrofonu; zwraca, czy się udało.

        allowCovered - tryb globalny: gdy przycisk zasłania inne okno, kliknięcie idzie do okna treści Claude.

        Kliknięcie, a nie przytrzymanie: przytrzymanie komunikatami psuje każdy ruch prawdziwej myszy nad oknem
        (Chromium uznaje wtedy przycisk za puszczony). Kliknięty mikrofon nagrywa do kliknięcia w „Stop dictation”."""
        center = self.micCenter(hwnd)
        target = self.visibleTarget(hwnd, center) if center else None
        if not target and center and allowCovered:
            target = renderWidget(hwnd)
        if not target:
            return False
        self.clickAt(target, center)
        self.pressedTarget = target
        return True

    def releaseMic(self, hwnd):
        """Kończy dyktowanie włączone przez pressMic (także gdy na wierzchu jest już inne okno)."""
        target, self.pressedTarget = self.pressedTarget, None
        if target and user32.IsWindow(target):
            self.stopDictation(hwnd, target)

    # endregion

    # region Wiadomość

    def promptText(self, hwnd):
        """Tekst w polu wiadomości albo None, gdy pola nie ma."""
        element = self.findByName(hwnd, PROMPT_NAMES)
        if not element:
            return None
        variant = Variant()
        try:
            if callMethod(element, GET_CURRENT_PROPERTY_VALUE, (ctypes.c_int, ctypes.POINTER(Variant)),
                          UIA_VALUE_VALUE_PROPERTY_ID, ctypes.byref(variant)) != 0:
                return None
            return ctypes.wstring_at(variant.value) if variant.vt == VT_BSTR and variant.value else ""
        finally:
            oleaut32.VariantClear(ctypes.byref(variant))
            release(element)

    def invokeByName(self, hwnd, names):
        """Naciska przycisk o jednej z nazw przez UI Automation (bez myszy); zwraca, czy się udało."""
        button = self.findByName(hwnd, names)
        if not button:
            return False
        try:
            pattern = getObject(button, GET_CURRENT_PATTERN, (ctypes.c_int,), UIA_INVOKE_PATTERN_ID)
            invoke = queryInterface(pattern, IID_INVOKE_PATTERN) if pattern else None
            release(pattern)
            if not invoke:
                return False
            isInvoked = callMethod(invoke, INVOKE, ()) == 0
            release(invoke)
            return isInvoked
        finally:
            release(button)

    def stopDictation(self, hwnd, target=None):
        """Kończy nagrywanie kliknięciem w „Stop dictation”, gdy jeszcze trwa; zwraca, czy trzeba było.

        target - okno z chwili startu (działa, nawet gdy Claude jest zasłonięty); bez niego przycisk musi być widoczny.
        Przycisk reaguje tylko na zdarzenia myszy (Invoke z UI Automation nic nie robi)."""
        element = self.findByName(hwnd, STOP_DICTATION_NAMES)
        if not element:
            return False
        try:
            center = self.visibleCenter(element)
        finally:
            release(element)
        target = target or (self.visibleTarget(hwnd, center) if center else None)
        if not center or not target:
            return False
        self.clickAt(target, center)
        return True

    def send(self, hwnd, target):
        """Wysyła wiadomość: przyciskiem wysyłania, a gdy go nie ma, klawiszem Enter w polu wiadomości."""
        if self.invokeByName(hwnd, SEND_BUTTON_NAMES):
            return "button"
        prompt = self.findByName(hwnd, PROMPT_NAMES)
        if prompt:
            callMethod(prompt, SET_FOCUS, ())
            release(prompt)
        if not target or not user32.IsWindow(target):
            return None
        user32.PostMessageW(target, WM_KEYDOWN, VK_RETURN, ENTER_DOWN_PARAM)
        user32.PostMessageW(target, WM_CHAR, VK_RETURN, ENTER_DOWN_PARAM)
        user32.PostMessageW(target, WM_KEYUP, VK_RETURN, ENTER_UP_PARAM)
        return "enter"

    # endregion
