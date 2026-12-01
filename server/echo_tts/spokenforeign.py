"""Angielska wymowa angielskich słów w polskim tekście: polski głos dostaje angielskie fonemy (zapis Pipera [[ … ]]).

Fonemy angielskie (espeak, en-us) są zamieniane na najbliższe polskie głoski, bo polski model ich nie ćwiczył:
brzmi to jak Polak, który dobrze wymawia angielskie słowo. Działa tylko dla polskiego głosu.
"""
import re
from functools import lru_cache

try:
    from piper import PiperVoice
    from piper.phonemize_espeak import EspeakPhonemizer
except ImportError:  # test bez Pipera: funkcja zostawia tekst bez zmian
    PiperVoice = None
    EspeakPhonemizer = None

from .languages import STOPWORDS

# region Ustawienia

# Języki tekstu, dla których działa angielska wymowa (zamiana głosek jest dopasowana do polskiego).
SUPPORTED_LANGUAGES = {"pl"}
# Głos espeak, którym liczone są angielskie fonemy.
ENGLISH_ESPEAK_VOICE = "en-us"
# Znaczniki kodu (`…`) wstawiane w text.py: słowa między nimi są czytane po angielsku.
CODE_START = "\ue000"
CODE_END = "\ue001"

# Angielskie głoski → najbliższe polskie (najpierw dłuższe zapisy).
PHONEME_MAP = [
    ("oʊ", "ɔw"), ("eɪ", "ɛj"), ("aʊ", "aw"), ("aɪ", "aj"), ("ɔɪ", "ɔj"), ("ɚ", "ɛr"), ("ɜː", "ɛr"), ("ɝ", "ɛr"),
    ("ɹ", "r"), ("θ", "f"), ("ð", "d"), ("ʌ", "a"), ("æ", "ɛ"), ("ɪ", "i"), ("ɾ", "t"), ("ʊ", "u"), ("ᵻ", "ɛ"),
    ("ɑ", "a"), ("ə", "ɛ"), ("h", "x"), ("ː", ""), ("ɐ", "a"), ("ɒ", "ɔ"), ("o", "ɔ"), ("e", "ɛ"),
]
# Po tych głoskach krótkie „i” staje się polskim „y” (inaczej „zi” brzmi jak „ź”, „si” jak „ś”).
SOFTENING_BEFORE_I = re.compile(r"(ts|dz|s|z|n|ʃ|ʒ)(ˌ|ˈ)?(ɪ|i(?!ː)|ᵻ)")

# Częste angielskie słowa (bez słów, które są też polskie, np. „test”, „plan”, „most”, „data”).
ENGLISH_WORDS = set("""
the a an and or of to in on at for with from by as is are was were be been being am it its this that these those
you your yours we our they their he she his her him them me my mine not no yes all any some each every other
what which who whom whose when where why how there here then than so if else but because while about into over
under after before again just only also very more most less much many such own same both few
do does did done doing have has had having will would shall should can could may might must
get gets got getting set sets setting settings go goes going gone make makes made making take takes took taken
give gives gave given use uses used using see seen look looks looking find found work works worked working
run runs running ran start starts started starting stop stops stopped stopping open opens opened close closes
closed save saves saved load loads loaded loading read reads reading write writes writing written wrote
show shows showed shown hide hidden add adds added adding remove removes removed delete deletes deleted
update updates updated updating upgrade install installs installed installing uninstall download downloads
downloaded upload uploads uploaded build builds building built deploy deployed release released push pushed
pull pulled merge merged commit commits committed branch branches check checks checked checking
call calls called calling return returns returned send sends sent receive received fetch fetched
create creates created creating change changes changed changing fix fixes fixed fixing try tries tried
need needs needed want wants wanted know knows knew known think thinks thought say says said tell told
keep keeps kept let lets help helps helped click clicked press pressed select selected enable enabled disable
disabled toggle switch switched reset restart restarted reload reloaded refresh refreshed clear cleared
file files path paths name names title value values key keys item items list lists
page pages site website home main default custom new old next previous last first second third
server servers client clients user users account accounts password login logout sign profile
error errors warning warnings message messages event events request requests response responses
issue issues feature features bug bugs pull request requests repository repositories readme changelog
launcher download player speaker speakers voice voices sound sounds audio video videos stream streaming
screen window windows button buttons menu panel tab tabs field fields input output source target
string strings number numbers boolean true false null none empty array object objects class classes
function functions method methods module modules package packages library libraries framework
component components hook hooks state store cache config configuration options option setup
token tokens model models prompt prompts agent agents tool tools plugin plugins extension
database query queries table tables row rows column columns index schema
frontend backend framework runtime script scripts shell terminal command commands
the quick brown fox jumps lazy dog cat
good great best better bad worse worst nice cool awesome easy hard simple fast slow high low big small
small large long short full free ready right left top bottom up down out off
day days week weeks month months year years time times today tomorrow yesterday now later soon
world people thing things way ways life work weather water thank thanks please sorry hello hi bye
drink cup coffee tea
getting started quick guide tutorial docs documentation overview introduction
something anything nothing everything someone anyone everyone
""".split())
# Angielskie słowa funkcyjne (przedimki, zaimki, przyimki, spójniki, czasowniki posiłkowe). W polskim zdaniu są
# czytane po angielsku tylko w grupie z angielskim słowem treściowym („on click”, „the same file”), bo samotne
# bywają polskimi słowami: „on”, „my”, „go”, „no”, „same”.
FUNCTION_WORDS = set("""
the a an and or of to in on at for with from by as is are was were be been being am it its this that these those
you your yours we our they their he she his her him them me my mine not no yes all any some each every other
what which who whom whose when where why how there here then than so if else but because while about into over
under after before again just only also very more most less much many such own same both few up down out off
do does did done have has had will would shall should can could may might must go let
""".split())
# Słowa, które w polskim tekście zawsze zostają polskie, choć nie mają polskich liter (tu dopisujemy znalezione pomyłki).
POLISH_WORDS = set("""
a i o u w z na do od po za ze we to ta ten tak nie nic co czy jak gdy jest sa byc ma mam masz moze
plan test status problem start film port link tag post list most data pole las kot dom park hotel radio
idea moment dokument element argument fragment kontakt format system program projekt raport serwer
folder plik strona wideo kanal temat model forum blog
but
""".split())
# Litery tylko polskie: słowo z nimi zawsze zostaje polskie.
POLISH_LETTERS = set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")
# Najkrótsze słowo rozpoznawane po samej pisowni (krótsze, np. rozszerzenia „docx”, „tsx”, zostają polskie).
MIN_PATTERN_WORD = 5
# Najkrótsze słowo w kodzie czytane po angielsku bez innych cech (krótsze to zwykle rozszerzenia i skróty).
MIN_CODE_WORD = 4
# Cechy pisowni typowo angielskiej i typowo polskiej (dla słów spoza list).
ENGLISH_PATTERN = re.compile(r"th|sh|ck|ee|oo|igh|tion|ph|q|x|v|ing$|ness$|ous$|ble$|ea", re.I)
POLISH_PATTERN = re.compile(r"rz|sz|cz|dz|ch|w[bcdfghjklmnprstwz]|[^aeiouy ]j|j$|ie|ów|ych$|ego$|ami$|ach$", re.I)
# Słowo w tekście: litery z ewentualnym apostrofem („don't”) albo identyfikator z podkreśleniem.
WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?(?:_[^\W\d_]+)*")

# endregion


# region Słowa


def isCodeWord(word):
    """Identyfikator: camelCase/PascalCase z wielką literą w środku (GitHub, getVoice) albo snake_case."""
    return "_" in word or bool(re.search(r"[a-z][A-Z]", word))


def isEnglishWord(word, nativeWords):
    """Czy słowo w polskim tekście czytać po angielsku (lista, potem cechy pisowni)."""
    lower = word.lower()
    if any(c in POLISH_LETTERS for c in word) or lower in nativeWords or lower in POLISH_WORDS:
        return False
    if lower in ENGLISH_WORDS:
        return True
    if len(lower) < MIN_PATTERN_WORD or POLISH_PATTERN.search(lower):
        return False
    return bool(ENGLISH_PATTERN.search(lower))


def isEnglishSentence(sentence):
    """Całe zdanie po angielsku: co najmniej 2 angielskie słowa funkcyjne i więcej niż polskich, bez polskich liter."""
    if any(c in POLISH_LETTERS for c in sentence):
        return False
    words = [w.lower() for w in WORD.findall(sentence)]
    if len(words) < 3:
        return False
    english = sum(1 for w in words if w in STOPWORDS["en"].split())
    polish = sum(1 for w in words if w in STOPWORDS["pl"].split())
    return english >= 2 and english > polish


def shouldSkip(word):
    """Słowa, których nie ruszamy: jednoliterowe i skróty wielkimi literami (czytane po polsku: TCP, API)."""
    return len(word) < 2 or (word.isupper() and len(word) <= 5)


# endregion


# region Fonemy


@lru_cache(maxsize=1)
def phonemizer():
    """Wspólny fonemizer espeak (ten sam, którego używa Piper); None bez Pipera."""
    if EspeakPhonemizer is None:
        return None
    return EspeakPhonemizer(PiperVoice.espeak_data_dir)


@lru_cache(maxsize=4096)
def englishPhonemes(phrase):
    """Angielska wymowa frazy zapisana polskimi głoskami (np. „getting started” → „ɡˈɛtiŋ stˈartɛd”)."""
    engine = phonemizer()
    if engine is None:
        return None
    sentences = engine.phonemize(ENGLISH_ESPEAK_VOICE, phrase)
    phonemes = " ".join("".join(s) for s in sentences if s).strip()
    phonemes = SOFTENING_BEFORE_I.sub(lambda m: m.group(1) + (m.group(2) or "") + "ɨ", phonemes)
    for english, polish in PHONEME_MAP:
        phonemes = phonemes.replace(english, polish)
    # „server is” → „ɛr” + „r” łączące: jedno „r”.
    phonemes = phonemes.replace("rr", "r")
    return phonemes or None


# endregion


# region Tekst


def nativeVocabulary(code):
    """Słowa, które Echo samo wstawia w tym języku (plik, folder, link do…): nigdy po angielsku."""
    from .spokenlinks import LINK_PREFIXES, LINK_TEMPLATES
    from .spokenpaths import PATH_WORDS
    from .spokenslashes import MONTHS, OR_WORDS, PART_PHRASES, PER_PHRASES

    texts = list(PATH_WORDS.get(code, {}).values()) + [LINK_PREFIXES.get(code, ""), OR_WORDS.get(code, "")]
    texts += [t for pair in LINK_TEMPLATES.get(code, {}).values() for t in pair if t]
    texts += [MONTHS.get(code, ""), PART_PHRASES.get(code, ""), PER_PHRASES.get(code, "")]
    # Angielskie słowa z szablonów („pull request”) mogą brzmieć po angielsku.
    return {w.lower() for t in texts for w in WORD.findall(t)} - ENGLISH_WORDS


def markEnglish(text, language):
    """Zamienia angielskie słowa w tekście na bloki [[ fonemy ]]; znaczniki kodu decydują o słowach w `…`."""
    code = (language or "").split("_")[0]
    if code not in SUPPORTED_LANGUAGES or phonemizer() is None:
        return text
    native = nativeVocabulary(code)
    pieces = []
    for sentence in re.split(r"(?<=[.!?…])(\s+)|(\n)", text):
        if not sentence:
            continue
        pieces.append(markSentence(sentence, native, isEnglishSentence(sentence.replace(CODE_START, "").replace(CODE_END, ""))))
    return "".join(pieces)


def markSentence(sentence, native, isEnglish):
    """Jedno zdanie: kolejne angielskie słowa (rozdzielone tylko spacjami) tworzą jeden blok fonemów."""
    # Najpierw lista elementów: (tekst, czy angielskie słowo, czy słabe); znaczniki kodu przełączają tryb kodu.
    # Słabe = słowo funkcyjne rozpoznane tylko z listy: samo nie wystarcza, żeby grupa była czytana po angielsku.
    items = []
    isInCode = False
    for token in re.split(f"([{CODE_START}{CODE_END}])", sentence):
        if token in (CODE_START, CODE_END):
            isInCode = token == CODE_START
            continue
        position = 0
        for match in WORD.finditer(token):
            if match.start() > position:
                items.append((token[position:match.start()], False, False))
            word = match.group(0)
            english = False
            isWeak = False
            if not shouldSkip(word) and word.lower() not in native and not any(c in POLISH_LETTERS for c in word):
                isStrong = isEnglish or isCodeWord(word) or (isInCode and len(word) >= MIN_CODE_WORD)
                english = isStrong or isEnglishWord(word, native)
                isWeak = english and not isStrong and word.lower() in FUNCTION_WORDS
            items.append((word, english, isWeak))
            position = match.end()
        if position < len(token):
            items.append((token[position:], False, False))
    # Potem łączenie: angielskie słowa przedzielone samymi spacjami idą do jednego bloku [[ … ]].
    result = []
    index = 0
    while index < len(items):
        text, english, isWeak = items[index]
        if not english:
            result.append(text)
            index += 1
            continue
        group = [text]
        raw = [text]
        isAllWeak = isWeak
        index += 1
        while index + 1 < len(items) and items[index][0].isspace() and items[index + 1][1]:
            group.append(items[index + 1][0])
            raw += [items[index][0], items[index + 1][0]]
            isAllWeak = isAllWeak and items[index + 1][2]
            index += 2
        # Same słowa funkcyjne bez angielskiego słowa treściowego („te same”, „my go znamy”) zostają polskie.
        if isAllWeak:
            result.append("".join(raw))
            continue
        phrase = re.sub(r"([a-z])([A-Z])", r"\1 \2", " ".join(w.replace("_", " ") for w in group))
        phonemes = englishPhonemes(phrase)
        result.append(f"[[ {phonemes} ]]" if phonemes else " ".join(group))
    return "".join(result)


def stripMarkers(text):
    """Usuwa znaczniki kodu (po obróbce)."""
    return text.replace(CODE_START, "").replace(CODE_END, "")


# endregion