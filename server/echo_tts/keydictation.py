"""Dyktowanie z klawisza (tylko Windows): przytrzymanie klawisza dyktowania nagrywa w oknie Claude.

- Przytrzymanie (dłużej niż HOLD_SECONDS): nagrywa; puszczenie kończy nagrywanie, tekst zostaje w polu.
  Nagrywanie włącza kliknięcie w mikrofon, a kończy kliknięcie w „Stop dictation” (claudewindow.py).
- Nagraj i wyślij: gdy przy puszczeniu klawisza dyktowania klawisz wysyłania (domyślnie prawy Shift) jest wciśnięty
  albo był puszczony najwyżej SEND_KEY_GRACE_SECONDS wcześniej (puszczenie obu naraz), wiadomość jest wysyłana,
  gdy tekst z dyktowania przestanie się zmieniać. Klawisz wysyłania można w trakcie wcisnąć i puścić (rozmyślić się).
- Start tylko wtedy, gdy Claude jest na wierzchu i widać pole wiadomości z przyciskiem dyktowania. W trakcie
  nagrywania można przejść do innych okien: liczy się tylko puszczenie klawisza.
- Tryb globalny (dictationScope "global"): klawisz działa w każdym programie; nagrywa okno Claude w tle (widoczne
  na ekranie, także zasłonięte, nie zminimalizowane). Kliknięcia idą komunikatami, więc fokus zostaje w programie.
- Klawisz dyktowania, który nie jest modyfikatorem (np. „/”), w oknie Claude jest zatrzymywany; krótkie stuknięcie
  oddaje go (wstrzyknięte naciśnięcie, więc znak się wpisuje), a inny klawisz naciśnięty przy wciśniętym klawiszu
  dyktowania (szybkie pisanie) wpisuje najpierw ten znak, potem nowy klawisz. Przytrzymanie: nic się nie wpisuje.
- Inny klawisz (poza klawiszem wysyłania) naciśnięty przed startem nagrywania albo w pierwszej sekundzie
  nagrywania (np. Ctrl+C) anuluje - to zwykły skrót; nagranie jest przerywane bez wysyłania.

Hak klawiatury (WH_KEYBOARD_LL) działa tylko, gdy funkcja jest włączona albo trwa przypisywanie klawisza.
Wywołanie haka musi być szybkie, więc tylko decyduje, czy zatrzymać klawisz, i przekazuje zdarzenie do wątku.
"""
import ctypes
import queue
import threading
import time
from ctypes import wintypes

from .claudewindow import ClaudeWindow, backgroundClaudeWindow, foregroundClaudeWindow
from .wincom import user32

# Klawisz trzymany dłużej niż tyle sekund zaczyna nagrywanie (krótsze naciśnięcie nic nie robi).
HOLD_SECONDS = 0.25
# Klawisz wysyłania puszczony najwyżej tyle sekund przed klawiszem dyktowania też wysyła (puszczenie obu naraz).
SEND_KEY_GRACE_SECONDS = 0.4
# Przypisywanie klawisza kończy się samo po tylu sekundach.
CAPTURE_TIMEOUT_SECONDS = 15
# Wysyłanie: najdłuższe czekanie na koniec nagrywania i na tekst z dyktowania.
SEND_WAIT_SECONDS = 15
# Gdy po końcu nagrywania nowy tekst nie pojawi się w tylu sekundach, wysyłamy to, co jest w polu (albo nic).
NO_NEW_TEXT_SECONDS = 1.5
# Nowy tekst z dyktowania uznajemy za gotowy, gdy przez tyle sekund się nie zmienia.
SEND_STABLE_SECONDS = 0.4
# Co ile sekund sprawdzać pole wiadomości przed wysłaniem.
SEND_POLL_SECONDS = 0.1
# Po puszczeniu przycisku aplikacja jeszcze chwilę nagrywa i zamienia mowę na tekst.
SEND_START_DELAY_SECONDS = 0.15
# Inny klawisz w ciągu tylu sekund od startu nagrywania przerywa je bez wysyłania: to był skrót
# z klawiszem dyktowania (np. Ctrl trzymany chwilę przed X przy Ctrl+X). Później inne klawisze nie przeszkadzają.
COMBO_CANCEL_SECONDS = 1.0
# Po tylu sekundach od puszczenia sprawdzamy, czy aplikacja naprawdę skończyła nagrywać (zapas, gdyby zgubiła
# kliknięcie w „Stop dictation”; dłużej niż trwa zwykłe zatrzymanie, żeby drugie kliknięcie nie włączyło nagrywania).
RELEASE_CHECK_SECONDS = 1.0
# Co ile sekund wątek haka sprawdza, czy hak ma być założony, i co ile zakłada go od nowa
# (Windows po cichu zdejmuje hak, który kiedyś odpowiadał za wolno).
HOOK_CHECK_MS = 500
HOOK_RENEW_SECONDS = 60
DEFAULT_DICTATION_KEY = 0xA3  # prawy Ctrl
DEFAULT_SEND_KEY = 0xA1  # prawy Shift

VK_ESCAPE = 0x1B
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

WH_KEYBOARD_LL = 13
WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP = 0x0100, 0x0101, 0x0104, 0x0105
WM_TIMER = 0x0113
LLKHF_INJECTED = 0x10
LLKHF_EXTENDED = 0x01
INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY, KEYEVENTF_KEYUP = 0x0001, 0x0002
MAPVK_VK_TO_VSC_EX = 4
VK_LCONTROL = 0xA2
# Prawy Alt (AltGr) w układach takich jak polski przychodzi z fałszywym lewym Ctrl o tym kodzie skanowania.
ALTGR_FAKE_CTRL_SCAN_CODE = 0x21D


class KbdLlHookStruct(ctypes.Structure):
    """Dane zdarzenia klawiatury z haka niskiego poziomu."""

    _fields_ = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("extraInfo", ctypes.c_size_t),
    ]


class KeybdInput(ctypes.Structure):
    """Naciśnięcie klawisza dla SendInput."""

    _fields_ = [
        ("vk", wintypes.WORD),
        ("scan", wintypes.WORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("extraInfo", ctypes.c_size_t),
    ]


class InputUnion(ctypes.Union):
    """Część zmienna struktury INPUT (rozmiar jak dla myszy, największego wariantu)."""

    _fields_ = [("keyboard", KeybdInput), ("padding", ctypes.c_byte * 32)]


class Input(ctypes.Structure):
    """Struktura INPUT dla SendInput."""

    _fields_ = [("type", wintypes.DWORD), ("union", InputUnion)]


user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(Input), ctypes.c_int)


def injectKeys(keys):
    """Wstrzykuje naciśnięcia [(vk, kod skanowania, czy rozszerzony, czy puszczenie), ...] (flaga „sztuczne”)."""
    inputs = (Input * len(keys))()
    for index, (vk, scan, isExtended, isUp) in enumerate(keys):
        flags = (KEYEVENTF_EXTENDEDKEY if isExtended else 0) | (KEYEVENTF_KEYUP if isUp else 0)
        inputs[index].type = INPUT_KEYBOARD
        inputs[index].union.keyboard = KeybdInput(vk, scan, flags, 0, 0)
    user32.SendInput(len(keys), inputs, ctypes.sizeof(Input))


HookProc = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
user32.SetWindowsHookExW.restype = wintypes.HHOOK
user32.SetWindowsHookExW.argtypes = (ctypes.c_int, HookProc, wintypes.HINSTANCE, wintypes.DWORD)
user32.CallNextHookEx.restype = ctypes.c_ssize_t
user32.CallNextHookEx.argtypes = (wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
user32.UnhookWindowsHookEx.argtypes = (wintypes.HHOOK,)
user32.GetMessageW.argtypes = (ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT)
user32.SetTimer.argtypes = (wintypes.HWND, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p)
user32.GetKeyNameTextW.argtypes = (wintypes.LONG, wintypes.LPWSTR, ctypes.c_int)
user32.MapVirtualKeyW.argtypes = (wintypes.UINT, wintypes.UINT)


def keyName(vk):
    """Nazwa klawisza w języku Windows (np. „Right Ctrl”)."""
    scanCode = user32.MapVirtualKeyW(vk, MAPVK_VK_TO_VSC_EX)
    lParam = ((scanCode & 0xFF) << 16) | ((1 << 24) if scanCode & 0xFF00 else 0)
    buffer = ctypes.create_unicode_buffer(64)
    if user32.GetKeyNameTextW(lParam, buffer, len(buffer)) > 0:
        return buffer.value
    return f"0x{vk:02X}"


def keyMatches(vk, assigned):
    """Czy naciśnięty klawisz to przypisany (ogólny Shift/Ctrl/Alt pasuje do lewego i prawego)."""
    return vk == assigned or vk in GENERIC_KEYS.get(assigned, ())


class KeyDictation:
    """Dyktowanie z klawisza: hak klawiatury (wątek haka) i stany naciśnięć (wątek obsługi)."""

    def __init__(self, isClaudeRecording, onKeyAssigned, log):
        """isClaudeRecording() - czy Claude nagrywa; onKeyAssigned(nazwa ustawienia, vk) zapisuje klawisz; log(tekst)."""
        self.isClaudeRecording = isClaudeRecording
        self.onKeyAssigned = onKeyAssigned
        self.log = log
        self.isEnabled = False
        self.dictationKey = DEFAULT_DICTATION_KEY
        self.sendKey = DEFAULT_SEND_KEY
        # Tryb globalny: klawisz działa także wtedy, gdy na wierzchu jest inny program.
        self.isGlobal = False
        # Który klawisz jest przypisywany („key” albo „send”) i do kiedy.
        self.captureTarget = None
        self.captureUntil = 0.0
        self.events = queue.Queue()
        # Stan wspólny haka i wątku obsługi: czy trwa sekwencja, czy klawisz dyktowania jest wciśnięty.
        self.isSequenceActive = False
        self.isKeyDown = False
        self.suppressedKeys = set()
        # Zatrzymane naciśnięcie klawisza dyktowania (vk, kod skanowania, rozszerzony), którego znak jeszcze nie
        # trafił do programu: oddajemy go przy stuknięciu albo przy szybkim pisaniu; None po starcie nagrywania.
        self.pendingTap = None
        # Numer nagrania: nowe nagranie unieważnia czekające wysyłki poprzednich.
        self.recordingNumber = 0
        # Klawisz wysyłania: czy jest wciśnięty i kiedy był ostatnio puszczony.
        self.isSendKeyDown = False
        self.sendKeyReleasedAt = 0.0
        self.hookProc = HookProc(self.onHook)
        self.hook = None

    # region Ustawienia

    def applyConfig(self, config):
        """Bierze ustawienia z config.json (włączenie, klawisz dyktowania, klawisz wysyłania)."""
        self.isEnabled = bool(config.get("keyDictation", False))
        self.dictationKey = int(config.get("dictationKey", DEFAULT_DICTATION_KEY))
        self.sendKey = int(config.get("dictationSendKey", DEFAULT_SEND_KEY))
        self.isGlobal = config.get("dictationScope", "claude") == "global"

    @property
    def capturing(self):
        """Który klawisz jest teraz przypisywany („key”, „send”) albo None."""
        return self.captureTarget if time.time() < self.captureUntil else None

    def startCapture(self, target):
        """Następny naciśnięty (dozwolony) klawisz zostanie klawiszem dyktowania („key”) albo wysyłania („send”)."""
        self.captureTarget = "send" if target == "send" else "key"
        self.captureUntil = time.time() + CAPTURE_TIMEOUT_SECONDS

    def cancelCapture(self):
        """Kończy przypisywanie klawisza bez zmian."""
        self.captureUntil = 0.0

    def status(self):
        """Stan do /status: ustawienia i nazwy klawiszy."""
        return {
            "keyDictationAvailable": True,
            "keyDictation": self.isEnabled,
            "dictationKey": self.dictationKey,
            "dictationKeyName": keyName(self.dictationKey),
            "dictationSendKey": self.sendKey,
            "dictationSendKeyName": keyName(self.sendKey),
            "dictationScope": "global" if self.isGlobal else "claude",
            "capturingKey": self.capturing,
        }

    # endregion

    # region Hak klawiatury

    def start(self):
        """Uruchamia wątek haka i wątek obsługi naciśnięć."""
        threading.Thread(target=self.runHookThread, daemon=True).start()
        threading.Thread(target=self.runWorker, daemon=True).start()

    def runHookThread(self):
        """Pętla komunikatów wątku haka; co HOOK_CHECK_MS zakłada albo zdejmuje hak według ustawień."""
        user32.SetTimer(None, 0, HOOK_CHECK_MS, None)
        hookedAt = 0.0
        message = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            if message.message != WM_TIMER:
                continue
            isNeeded = self.isEnabled or self.capturing is not None
            # Zakładamy od nowa co jakiś czas, ale nie w trakcie sekwencji (zgubilibyśmy puszczenie klawisza).
            isStale = time.time() - hookedAt > HOOK_RENEW_SECONDS and not self.isSequenceActive
            if self.hook and (not isNeeded or isStale):
                user32.UnhookWindowsHookEx(self.hook)
                self.hook = None
            if isNeeded and not self.hook:
                self.hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self.hookProc, None, 0)
                hookedAt = time.time()

    def onHook(self, code, wParam, lParam):
        """Wywołanie haka: przekazuje zdarzenie do wątku obsługi; zwraca 1, gdy klawisz ma nie dotrzeć do programów."""
        try:
            if code == 0 and self.handleKey(wParam, ctypes.cast(lParam, ctypes.POINTER(KbdLlHookStruct)).contents):
                return 1
        except Exception:
            pass
        return user32.CallNextHookEx(None, code, wParam, lParam)

    def handleKey(self, wParam, data):
        """Decyduje szybko o jednym zdarzeniu klawiatury; zwraca, czy je zatrzymać."""
        if data.flags & LLKHF_INJECTED:
            return False
        vk = data.vkCode
        # Fałszywy Ctrl od AltGr pomijamy, żeby prawy Alt był jednym klawiszem (przypisanie, anulowanie skrótem).
        if vk == VK_LCONTROL and data.scanCode == ALTGR_FAKE_CTRL_SCAN_CODE:
            return False
        isDown = wParam in (WM_KEYDOWN, WM_SYSKEYDOWN)
        if self.capturing is not None:
            if isDown:
                self.events.put(("capture", vk, False))
            return True
        if not self.isEnabled:
            return False
        if keyMatches(vk, self.sendKey):
            # Klawisz wysyłania nie jest „innym klawiszem”: tylko zapamiętujemy jego stan (nie zatrzymujemy go).
            self.isSendKeyDown = isDown
            if not isDown:
                self.sendKeyReleasedAt = time.time()
            return False
        if not keyMatches(vk, self.dictationKey):
            if isDown and (self.isSequenceActive or self.isKeyDown):
                self.events.put(("other", vk, False))
                pending, self.pendingTap = self.pendingTap, None
                if pending:
                    # Szybkie pisanie: najpierw zatrzymany znak klawisza dyktowania, potem ten klawisz (kolejność).
                    injectKeys([pending + (False,), pending + (True,), (vk, data.scanCode, bool(data.flags & LLKHF_EXTENDED), False)])
                    return True
            return False
        if isDown:
            if self.isKeyDown:
                # Powtórzenie trzymanego klawisza: tylko zatrzymujemy je tak samo jak pierwsze naciśnięcie.
                return vk in self.suppressedKeys
            self.isKeyDown = True
            self.events.put(("down", vk, False))
            # Modyfikatory przechodzą zawsze; inne klawisze zatrzymujemy w Claude i w trakcie sekwencji.
            if vk not in MODIFIER_KEYS and (self.isSequenceActive or self.isGlobal or foregroundClaudeWindow()):
                self.suppressedKeys.add(vk)
                self.pendingTap = (vk, data.scanCode, bool(data.flags & LLKHF_EXTENDED))
                return True
            return False
        self.isKeyDown = False
        pending, self.pendingTap = self.pendingTap, None
        if pending:
            # Krótkie stuknięcie (nagrywanie nie wystartowało): oddajemy znak programowi.
            injectKeys([pending + (False,), pending + (True,)])
        # Wysyłamy, gdy klawisz wysyłania jest wciśnięty albo puszczony przed chwilą (puszczenie obu naraz).
        isSend = self.isSendKeyDown or time.time() - self.sendKeyReleasedAt <= SEND_KEY_GRACE_SECONDS
        self.events.put(("up", vk, isSend))
        if vk in self.suppressedKeys:
            self.suppressedKeys.discard(vk)
            return True
        return False

    # endregion

    # region Obsługa naciśnięć

    def runWorker(self):
        """Wątek obsługi: stany sekwencji naciśnięć, liczniki czasu i sterowanie oknem Claude."""
        window = ClaudeWindow()
        state = "idle"
        deadline = 0.0
        hwnd = None
        textBefore = None
        recordingStartedAt = 0.0
        while True:
            timeout = max(0.0, deadline - time.time()) if state == "pressed" else None
            try:
                kind, vk, isSend = self.events.get(timeout=timeout)
            except queue.Empty:
                kind, vk, isSend = "timer", None, False
            try:
                if kind == "capture":
                    self.assignKey(vk)
                    continue
                if kind == "down" and state == "idle":
                    hwnd = foregroundClaudeWindow() or (backgroundClaudeWindow() if self.isGlobal else None)
                    if hwnd:
                        state, deadline = "pressed", time.time() + HOLD_SECONDS
                elif kind == "up" and state in ("pressed", "cancelled"):
                    # Krótkie stuknięcie albo koniec przerwanego skrótu: nic nie robimy.
                    state = "idle"
                elif kind == "up" and state == "recording":
                    target = window.pressedTarget
                    window.releaseMic(hwnd)
                    self.log("KEYDICT  released" + (", sending" if isSend else ""))
                    threading.Thread(
                        target=self.finishRecording, args=(hwnd, target, textBefore, isSend), daemon=True
                    ).start()
                    state = "idle"
                elif kind == "other" and state == "recording" and time.time() - recordingStartedAt < COMBO_CANCEL_SECONDS:
                    # Skrót z klawiszem dyktowania: przerywamy nagranie i nic nie wysyłamy; czekamy na puszczenie klawisza.
                    target = window.pressedTarget
                    window.releaseMic(hwnd)
                    self.log("KEYDICT  cancelled (another key pressed: a shortcut)")
                    threading.Thread(target=self.finishRecording, args=(hwnd, target, None, False), daemon=True).start()
                    state = "cancelled"
                elif kind == "other" and state == "pressed":
                    # Inny klawisz przed startem nagrywania: zwykły skrót (np. Ctrl+C), nic nie nagrywamy.
                    state = "cancelled"
                elif kind == "timer" and state == "pressed":
                    state = "cancelled"
                    isWindowReady = hwnd == foregroundClaudeWindow() or (self.isGlobal and user32.IsWindow(hwnd))
                    if isWindowReady and self.isKeyDown:
                        # Nagrywanie: zatrzymany znak klawisza dyktowania już się nie wpisze.
                        self.pendingTap = None
                        # Tekst przed nagraniem: po nim poznajemy, czy dyktowanie już coś dopisało.
                        textBefore = window.promptText(hwnd)
                        if window.pressMic(hwnd, allowCovered=self.isGlobal):
                            state, recordingStartedAt = "recording", time.time()
                            self.recordingNumber += 1
                            self.log("KEYDICT  recording")
                        else:
                            self.log("KEYDICT  no dictation button (not in a chat with a message box)")
            except Exception as error:
                self.log(f"KEYDICT  error: {error}")
                window.releaseMic(hwnd)
                state = "idle"
            # Gdy klawisz już puszczony, „cancelled” nie ma na co czekać.
            if state == "cancelled" and not self.isKeyDown and kind != "other":
                state = "idle"
            self.isSequenceActive = state != "idle"

    def assignKey(self, vk):
        """Przypisywanie klawisza: Esc anuluje, zabronione klawisze i klawisz z drugiej roli są pomijane."""
        target = self.capturing
        if vk == VK_ESCAPE:
            self.cancelCapture()
            return
        other = self.sendKey if target == "key" else self.dictationKey
        if target is None or vk in FORBIDDEN_KEYS or keyMatches(vk, other) or keyMatches(other, vk):
            return
        self.cancelCapture()
        if target == "send":
            self.sendKey = vk
            self.onKeyAssigned("dictationSendKey", vk)
        else:
            self.dictationKey = vk
            self.onKeyAssigned("dictationKey", vk)
        self.log(f"KEYDICT  {target} key assigned: {keyName(vk)}")

    def finishRecording(self, hwnd, target, textBefore, isSend):
        """Po puszczeniu (osobny wątek): pilnuje, żeby nagrywanie się skończyło, i ewentualnie wysyła wiadomość."""
        window = ClaudeWindow()
        releasedAt = time.time()
        if isSend:
            self.sendWhenReady(window, hwnd, target, textBefore, releasedAt)
        else:
            time.sleep(RELEASE_CHECK_SECONDS)
            self.ensureStopped(window, hwnd, target)

    def ensureStopped(self, window, hwnd, target):
        """Zapas: gdy po puszczeniu aplikacja dalej nagrywa, klika „Stop dictation” jeszcze raz."""
        if window.stopDictation(hwnd, target):
            self.log("KEYDICT  still recording after release, clicked Stop dictation again")

    def sendWhenReady(self, window, hwnd, target, textBefore, releasedAt):
        """Czeka na koniec nagrywania i na tekst z dyktowania, potem wysyła wiadomość.

        Wysyła to, co jest w polu (klawisz wysyłania to wyraźna prośba), ale nie pustą wiadomość. Przerywa, gdy
        zaczęło się nowe nagranie (inaczej tekst następnego dyktowania wysłałby się w jego trakcie)."""
        recordingNumber = self.recordingNumber
        time.sleep(SEND_START_DELAY_SECONDS)
        end = releasedAt + SEND_WAIT_SECONDS
        isStopChecked = False
        stoppedAt = None
        text, stableSince = window.promptText(hwnd), time.time()
        while time.time() < end:
            if self.recordingNumber != recordingNumber:
                self.log("KEYDICT  new recording started, previous send dropped")
                return
            if not isStopChecked and time.time() - releasedAt >= RELEASE_CHECK_SECONDS:
                isStopChecked = True
                self.ensureStopped(window, hwnd, target)
            isRecording = self.isClaudeRecording()
            if not isRecording and stoppedAt is None:
                stoppedAt = time.time()
            # Gotowe: nagrywanie skończone, tekst stabilny i nowy (albo nowego nie ma od NO_NEW_TEXT_SECONDS).
            isNew = text != textBefore
            isGivenUp = stoppedAt is not None and time.time() - stoppedAt >= NO_NEW_TEXT_SECONDS
            if not isRecording and time.time() - stableSince >= SEND_STABLE_SECONDS and (isNew or isGivenUp):
                break
            time.sleep(SEND_POLL_SECONDS)
            current = window.promptText(hwnd)
            if current != text:
                text, stableSince = current, time.time()
        if self.recordingNumber != recordingNumber:
            return
        if not text or not text.strip():
            self.log("KEYDICT  empty message, not sent")
            return
        how = window.send(hwnd, target)
        self.log(f"KEYDICT  sent ({how}) {time.time() - releasedAt:.2f} s after release")

    # endregion
