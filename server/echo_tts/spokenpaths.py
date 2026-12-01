"""Czytanie ścieżek plików: tryb dosłowny (bez zmian), opisowy (dysk, foldery, plik) albo sama nazwa pliku."""
import re

# region Ustawienia

PATH_MODES = ("literal", "descriptive", "nameOnly")
DEFAULT_PATH_MODE = "descriptive"

# Zwroty zapowiedzi w języku czytanego tekstu; brak języka = angielski.
PATH_WORDS = {
    "en": {"file": "file", "folder": "folder", "onDrive": "on drive {drive}", "inFolder": "in folder"},
    "pl": {"file": "plik", "folder": "folder", "onDrive": "na dysku {drive}", "inFolder": "w folderze"},
    "de": {"file": "Datei", "folder": "Ordner", "onDrive": "auf Laufwerk {drive}", "inFolder": "im Ordner"},
    "fr": {"file": "fichier", "folder": "dossier", "onDrive": "sur le disque {drive}", "inFolder": "dans le dossier"},
    "it": {"file": "file", "folder": "cartella", "onDrive": "sul disco {drive}", "inFolder": "nella cartella"},
    "es": {"file": "archivo", "folder": "carpeta", "onDrive": "en el disco {drive}", "inFolder": "en la carpeta"},
    "pt": {"file": "arquivo", "folder": "pasta", "onDrive": "no disco {drive}", "inFolder": "na pasta"},
    "ru": {"file": "файл", "folder": "папка", "onDrive": "на диске {drive}", "inFolder": "в папке"},
    "uk": {"file": "файл", "folder": "тека", "onDrive": "на диску {drive}", "inFolder": "у теці"},
    "ja": {"file": "ファイル", "folder": "フォルダー", "onDrive": "ドライブ{drive}", "inFolder": "フォルダー"},
    "zh": {"file": "文件", "folder": "文件夹", "onDrive": "{drive}盘", "inFolder": "文件夹"},
}

# Ścieżka Windows: litera dysku, foldery (mogą mieć spacje, bo kończy je „\”), ostatni człon bez spacji.
WINDOWS_PATH = re.compile(r"\b[A-Za-z]:[\\/](?:[^\\/\n:*?\"<>|\ue000\ue001]+[\\/])*[^\s\\/:*?\"<>|\ue000\ue001]*")
# Ścieżka uniksowa albo względna: co najmniej jeden „/” między członami bez spacji.
UNIX_PATH = re.compile(r"(?<![\w/.:~-])(?:~|\.{1,2})?/?(?:[\w.@+-]+/)+[\w.@+-]*")
# Rozszerzenie pliku: 1-5 liter/cyfr na końcu, z co najmniej jedną literą.
EXTENSION = re.compile(r"^(?P<stem>.+?)\.(?P<ext>(?=[0-9]*[A-Za-z])[A-Za-z0-9]{1,5})$")
# Losowe ciągi szesnastkowe (np. „8f3a2c” w „tmp_8f3a2c”) - pomijane w nazwach.
HEX_TOKEN = re.compile(r"^(?=.*\d)(?=.*[a-fA-F])[0-9a-fA-F]{6,}$")
# Znaki kończące zdanie, które przykleiły się do końca ścieżki.
TRAILING_PUNCTUATION = ".,;:!?)]}'\""

# endregion


# region Nazwy


def speakableName(name):
    """Zamienia człon ścieżki na słowa: myślniki, podkreślenia i kropki stają się spacjami, losowe ciągi znikają."""
    words = [w for w in re.split(r"[\s_\-–—.]+", name) if w and not HEX_TOKEN.match(w)]
    return " ".join(words)


def splitFileName(name):
    """Dzieli nazwę na część główną i rozszerzenie; folder albo plik bez rozszerzenia - rozszerzenie puste."""
    match = EXTENSION.match(name.lstrip("."))
    if not match:
        return name, ""
    return match.group("stem"), match.group("ext").lower()


# endregion


# region Ścieżki


def describePath(raw, mode, language):
    """Zwraca ścieżkę w wybranym trybie czytania (raw = dokładnie to, co było w tekście)."""
    path = raw.rstrip(TRAILING_PUNCTUATION)
    tail = raw[len(path):]
    words = PATH_WORDS.get((language or "en").split("_")[0], PATH_WORDS["en"])
    drive = None
    if re.match(r"^[A-Za-z]:[\\/]", path):
        drive, path = path[0].upper(), path[3:]
    parts = [p for p in re.split(r"[\\/]+", path) if p not in ("", ".", "..", "~")]
    if not parts and not drive:
        return raw
    if not parts:
        return f"{words['onDrive'].format(drive=drive)}{tail}"
    stem, ext = splitFileName(parts[-1])
    isFile = bool(ext)
    name = speakableName(stem) or stem
    nameText = f"{name}, {ext}" if ext else name
    kind = words["file"] if isFile else words["folder"]
    folders = [f for f in (speakableName(p) for p in parts[:-1]) if f]
    if mode == "nameOnly":
        return f"{kind} {nameText}{tail}"
    intro = kind + (f" {words['onDrive'].format(drive=drive)}" if drive else "")
    if not isFile:
        return f"{intro}: {', '.join(folders + [nameText])}{tail}"
    if folders:
        return f"{intro}, {words['inFolder']} {', '.join(folders)}: {nameText}{tail}"
    return f"{intro}: {nameText}{tail}"


def isUnixPath(raw):
    """Czy dopasowanie z „/” to naprawdę ścieżka, a nie np. „i/lub” czy „1/2”."""
    path = raw.rstrip(TRAILING_PUNCTUATION)
    if path.startswith(("/", "~/", "./", "../")) and len(path) > 2:
        return True
    if path.count("/") >= 2 or "_" in path:
        # Dwa ukośniki albo człon z podkreśleniem („server/echo_tts”) - to ścieżka, nie „i/lub”.
        return True
    return bool(EXTENSION.match(path.rsplit("/", 1)[-1]))


def replacePath(match, mode, language):
    """Opis jednej znalezionej ścieżki; gdy tuż przed nią stoi już „plik”/„folder”, słowo nie jest powtarzane."""
    spoken = describePath(match.group(0), mode, language)
    # Bez znaczników kodu (spokenforeign), które mogą stać tuż przed ścieżką.
    previous = match.string[:match.start()].replace("\ue000", " ").replace("\ue001", " ").rstrip().split()[-1:]
    first = spoken.split(" ", 1)
    kind = first[0].rstrip(",:").lower()
    if previous and len(first) == 2 and previous[0].lower().startswith(kind) and len(previous[0]) <= len(kind) + 2:
        # „plik plik” albo „w pliku plik” → bez powtórzenia.
        return first[1].lstrip(", ")
    return spoken


def speakPaths(text, mode, language):
    """Zamienia wszystkie ścieżki plików w tekście zgodnie z trybem; tryb dosłowny zostawia tekst bez zmian."""
    if mode not in PATH_MODES or mode == "literal":
        return text
    text = WINDOWS_PATH.sub(lambda m: replacePath(m, mode, language), text)
    return UNIX_PATH.sub(lambda m: replacePath(m, mode, language) if isUnixPath(m.group(0)) else m.group(0), text)


# endregion
