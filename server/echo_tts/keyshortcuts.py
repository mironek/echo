"""Skróty klawiszowe (tylko Windows): sterowanie czytaniem czterema przypisanymi klawiszami.

- Role: poprzednia sekcja, odtwórz/pauza, następna sekcja, stop (gdy nic nie gra: odtwórz od początku),
  wyciszenie (przełącza 🔊/🔇 jak głośnik na pasku).
- Domyślnie numpad w trybie strzałek (NumLock wyłączony): Num 4, Num 5, Num 6, Num 0 (kody z NUMPAD_ONLY, więc
  osobne strzałki i Insert działają normalnie, a gdy numpad wpisuje cyfry, Echo go nie rusza); wyciszenie: Num Del. Klawisze zmienia się
  w ustawieniach (przypisywanie naciśnięciem w keydictation.py, które pilnuje, żeby klawisz miał jedną rolę).
- Zakres (shortcutScope): "claude" - tylko gdy okno Claude jest na wierzchu, "global" - w każdym programie.
  Obsłużony klawisz jest zatrzymywany (cyfra się nie wpisuje); w innych programach przy zakresie "claude" przechodzi.

Hak klawiatury jest wspólny z dyktowaniem (keydictation.py): KeyDictation woła handleKey() dla każdego zdarzenia.
"""
import queue
import threading

from .claudewindow import foregroundClaudeWindow
from .keycodes import MODIFIER_KEYS, NUMPAD_ONLY, keyMatches, keyName

VK_CLEAR, VK_LEFT, VK_RIGHT, VK_INSERT, VK_DELETE = 0x0C, 0x25, 0x27, 0x2D, 0x2E
# Rola skrótu (akcja lektora) → ustawienie z jej klawiszem w config.json.
SHORTCUT_SETTINGS = {
    "prev": "shortcutPrevKey",
    "toggle": "shortcutToggleKey",
    "next": "shortcutNextKey",
    "stop": "shortcutStopKey",
    "mute": "shortcutMuteKey",
}
# Domyślne klawisze: numpad w trybie strzałek (Num 4, Num 5, Num 6, Num 0, wyciszenie Num Del).
DEFAULT_SHORTCUT_KEYS = {
    "prev": VK_LEFT | NUMPAD_ONLY,
    "toggle": VK_CLEAR | NUMPAD_ONLY,
    "next": VK_RIGHT | NUMPAD_ONLY,
    "stop": VK_INSERT | NUMPAD_ONLY,
    "mute": VK_DELETE | NUMPAD_ONLY,
}


class KeyShortcuts:
    """Skróty numpada: szybka decyzja w haku, akcje lektora w osobnym wątku."""

    def __init__(self, speaker, visibleSession, log, toggleMute=None):
        """speaker - lektor serwera; visibleSession() - czat na ekranie albo None; log(tekst) zapisuje do logu czytania;
        toggleMute() przełącza wyciszenie (zapis w config.json, pauza w trakcie czytania)."""
        self.speaker = speaker
        self.toggleMute = toggleMute
        self.visibleSession = visibleSession
        self.log = log
        self.isEnabled = False
        self.isGlobal = False
        # Klawisz każdej roli (kody z keycodes.py; 0 = brak).
        self.keys = dict(DEFAULT_SHORTCUT_KEYS)
        # Klawisze skrótów trzymane teraz: ich powtórzenia nie powtarzają akcji, puszczenie jest zatrzymywane jak wciśnięcie.
        self.heldKeys = set()
        self.events = queue.Queue()

    # region Ustawienia

    def applyConfig(self, config):
        """Bierze ustawienia z config.json (włączenie i zakres)."""
        self.isEnabled = bool(config.get("keyShortcuts", False))
        self.isGlobal = config.get("shortcutScope", "claude") == "global"
        for role, setting in SHORTCUT_SETTINGS.items():
            self.keys[role] = int(config.get(setting, DEFAULT_SHORTCUT_KEYS[role]))

    def status(self):
        """Stan do /status."""
        return {
            "keyShortcutsAvailable": True,
            "keyShortcuts": self.isEnabled,
            "shortcutScope": "global" if self.isGlobal else "claude",
            "shortcutKeyNames": {role: keyName(code) for role, code in self.keys.items()},
        }

    # endregion

    # region Obsługa klawiszy

    def start(self):
        """Uruchamia wątek wykonujący akcje (wywołanie haka musi być szybkie)."""
        threading.Thread(target=self.runWorker, daemon=True).start()

    def handleKey(self, vk, isExtended, isDown):
        """Wołane z haka klawiatury; zwraca, czy zatrzymać klawisz (obsłużony skrót).

        isExtended - flaga „rozszerzony”: mają ją osobne strzałki i Insert, klawisze numpada nie."""
        action = next((role for role, code in self.keys.items() if keyMatches(vk, isExtended, code)), None)
        if action is None:
            return False
        # Modyfikator przypisany do skrótu przechodzi dalej (zatrzymujemy tylko inne klawisze), żeby skróty z nim działały.
        isSuppressed = vk not in MODIFIER_KEYS
        if not isDown:
            if vk in self.heldKeys:
                self.heldKeys.discard(vk)
                return isSuppressed
            return False
        if vk in self.heldKeys:
            # Powtórzenie trzymanego klawisza: nie powtarzamy akcji.
            return isSuppressed
        if not self.isEnabled or not (self.isGlobal or foregroundClaudeWindow()):
            return False
        self.heldKeys.add(vk)
        self.events.put(action)
        return isSuppressed

    def runWorker(self):
        """Wątek akcji: przekazuje skróty do lektora."""
        while True:
            action = self.events.get()
            try:
                self.runAction(action)
            except Exception as error:
                self.log(f"SHORTCUT error: {error}")

    def runAction(self, action):
        """Jedna akcja skrótu na czacie z ekranu (jak przyciski paska: przełącza serwer na ten czat)."""
        speaker = self.speaker
        if action == "mute":
            # Wyciszenie jest wspólne dla wszystkich czatów: bez przełączania czatu.
            if self.toggleMute:
                self.toggleMute()
            return
        sessionId = self.visibleSession()
        if sessionId and sessionId != speaker.sessionId:
            speaker.loadSession(sessionId)
            self.log(f"SESSION  numpad switched to {sessionId[:8]}")
        self.log(f"USER     numpad {action} (state: {speaker.state})")
        if action == "prev":
            speaker.jump(-1)
        elif action == "next":
            speaker.jump(1)
        elif action == "toggle":
            speaker.playToggle()
        elif speaker.state == "idle":
            # 0 po zatrzymaniu: czytanie od początku.
            speaker.playToggle()
        else:
            speaker.stop()

    # endregion
