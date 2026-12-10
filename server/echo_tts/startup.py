"""Ustawienia startowe z pliku startup.json w folderze wtyczki: domyślne wartości nowej instalacji.

Plik czyta też mod (język interfejsu). Klucze zaczynające się od „_” to komentarze.
Brakujący plik albo klucz = wartość wbudowana poniżej.
"""
import json
import os

# Plik leży w folderze wtyczki, dwa poziomy nad tym modułem (server/echo_tts/ → wtyczka).
STARTUP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "startup.json")

# Tryby czytania: Ręcznie (nic samo), Wynik (po zakończeniu pracy od ostatniej odpowiedzi), Myślenie (tylko
# wiadomości w trakcie pracy, potwierdzone użyciem narzędzia), Na żywo (każda wiadomość od razu).
READING_MODES = ("manual", "thinking", "final", "live")

BUILT_IN = {
    "uiLanguage": "en",
    "readingMode": "live",
    "answerCue": True,
    "voice": "auto",
    "fallbackLanguage": "system",
    "speed": 1.0,
    "sounds": "soft",
    "memoryDays": 30,
    "visualizer": "wave",
    "visualizerColor": "orange",
    "pathReading": "descriptive",
    "linkReading": "descriptive",
    "announceLinks": True,
    "englishPronunciation": True,
    "readingIndicator": "arrow",
    "keyDictation": True,
    "dictationKey": 106,
    "dictationSendKey": 109,
    "dictationScope": "claude",
    "keyShortcuts": True,
    "shortcutScope": "claude",
    "shortcutPrevKey": 549,
    "shortcutToggleKey": 524,
    "shortcutNextKey": 551,
    "shortcutStopKey": 557,
    "shortcutMuteKey": 558,
    "defaultVoices": ["en_US-ryan-medium", "pl_PL-mc_speech-medium"],
}


def loadStartup():
    """Ustawienia startowe: startup.json nałożony na wartości wbudowane (błędny plik = same wbudowane)."""
    settings = dict(BUILT_IN)
    try:
        with open(STARTUP_PATH, encoding="utf-8") as f:
            saved = json.load(f)
        settings.update({key: value for key, value in saved.items() if not key.startswith("_")})
    except (OSError, ValueError):
        pass
    return settings


def defaultConfig(systemLanguage):
    """Ustawienia serwera (config.json) nowej instalacji, wyliczone z ustawień startowych."""
    startup = loadStartup()
    # „final” (Wynik) - dawniej „auto”; obie nazwy działają.
    mode = startup.get("readingMode", "live")
    mode = "final" if mode == "auto" else mode
    mode = mode if mode in READING_MODES else "live"
    sounds = startup.get("sounds", "soft")
    fallback = startup.get("fallbackLanguage", "system")
    return {
        "language": startup.get("voice", "auto"),
        "fallbackLanguage": systemLanguage if fallback == "system" else fallback,
        "speed": float(startup.get("speed", 1.0)),
        # Wyciszenie (głośnik na pasku): Echo samo nic nie czyta ani nie gra dźwięku wyniku, tryb się nie zmienia.
        "muted": False,
        "readingMode": mode,
        # Dźwięk wyniku: koniec pracy Claude'a sygnalizowany osobnym dźwiękiem (False = tylko start i koniec czytania).
        "answerCue": bool(startup.get("answerCue", True)),
        "soundCues": sounds != "off",
        "soundPack": sounds if sounds != "off" else "soft",
        "voiceForLanguage": {},
        "historyDays": int(startup.get("memoryDays", 30)),
        "visualizer": startup.get("visualizer", "wave"),
        "visualizerColor": startup.get("visualizerColor", "orange"),
        "pathReading": startup.get("pathReading", "descriptive"),
        "linkReading": startup.get("linkReading", "descriptive"),
        "announceLinks": bool(startup.get("announceLinks", True)),
        "englishPronunciation": bool(startup.get("englishPronunciation", True)),
        "readingIndicator": startup.get("readingIndicator", "arrow"),
        # Dyktowanie z klawisza (Windows): włączenie, kod klawisza (106 = Num *), kod klawisza wysyłania
        # trzymanego przy puszczeniu (109 = Num -).
        "keyDictation": bool(startup.get("keyDictation", True)),
        "dictationKey": int(startup.get("dictationKey", 106)),
        "dictationSendKey": int(startup.get("dictationSendKey", 109)),
        # Gdzie działa klawisz dyktowania: "claude" (tylko gdy Claude jest na wierzchu) albo "global" (wszędzie).
        "dictationScope": "global" if startup.get("dictationScope") == "global" else "claude",
        # Skróty klawiszowe (Windows): 4 przypisane klawisze (sekcja wstecz/dalej, odtwórz/pauza, stop); zakres jak przy dyktowaniu.
        "keyShortcuts": bool(startup.get("keyShortcuts", True)),
        "shortcutScope": "global" if startup.get("shortcutScope") == "global" else "claude",
        # Klawisze skrótów (kody z keycodes.py: vk + 0x200 = tylko numpad): Num 4, Num 5, Num 6, Num 0, wyciszenie Num Del.
        "shortcutPrevKey": int(startup.get("shortcutPrevKey", 549)),
        "shortcutToggleKey": int(startup.get("shortcutToggleKey", 524)),
        "shortcutNextKey": int(startup.get("shortcutNextKey", 551)),
        "shortcutStopKey": int(startup.get("shortcutStopKey", 557)),
        "shortcutMuteKey": int(startup.get("shortcutMuteKey", 558)),
    }
