"""Czytanie zapisów z ukośnikiem: słownik (TCP/IP, km/h, i/lub), ułamki (1/2 → „jedna druga”) i reguły zapasowe.

Ułamki i liczebniki pochodzą z num2words; bez tej biblioteki ułamek czytany jest jako „1 na 2”.
"""
import re

try:
    from num2words import num2words
except ImportError:  # starsza instalacja bez num2words - działa dalej, tylko bez słownych ułamków
    num2words = None

# region Ustawienia

# Zapisy z ukośnikiem czytane w ustalony sposób: klucz (dokładny albo małymi literami) -> tekst w języku.
# „*” = ten sam tekst w każdym języku, brak języka = „*” albo angielski.
SLASH_TERMS = {
    "tcp/ip": {"*": "TCP IP", "pl": "protokół TCP IP", "ru": "протокол TCP IP", "uk": "протокол TCP IP"},
    "i/lub": {"*": "i lub"},
    "and/or": {"*": "and or"},
    "und/oder": {"*": "und oder"},
    "et/ou": {"*": "et ou"},
    "e/o": {"*": "e o"},
    "y/o": {"*": "y o"},
    "и/или": {"*": "и или"},
    "і/або": {"*": "і або"},
    "km/h": {
        "en": "kilometers per hour", "pl": "kilometrów na godzinę", "de": "Kilometer pro Stunde",
        "fr": "kilomètres par heure", "it": "chilometri orari", "es": "kilómetros por hora",
        "pt": "quilômetros por hora", "ru": "километров в час", "uk": "кілометрів на годину",
        "ja": "キロメートル毎時", "zh": "公里每小时",
    },
    "m/s": {
        "en": "meters per second", "pl": "metrów na sekundę", "de": "Meter pro Sekunde", "fr": "mètres par seconde",
        "it": "metri al secondo", "es": "metros por segundo", "pt": "metros por segundo", "ru": "метров в секунду",
        "uk": "метрів на секунду", "ja": "メートル毎秒", "zh": "米每秒",
    },
    "MB/s": {
        "en": "megabytes per second", "pl": "megabajtów na sekundę", "de": "Megabyte pro Sekunde",
        "fr": "mégaoctets par seconde", "it": "megabyte al secondo", "es": "megabytes por segundo",
        "pt": "megabytes por segundo", "ru": "мегабайт в секунду", "uk": "мегабайт на секунду",
        "ja": "メガバイト毎秒", "zh": "兆字节每秒",
    },
    "GB/s": {
        "en": "gigabytes per second", "pl": "gigabajtów na sekundę", "de": "Gigabyte pro Sekunde",
        "fr": "gigaoctets par seconde", "it": "gigabyte al secondo", "es": "gigabytes por segundo",
        "pt": "gigabytes por segundo", "ru": "гигабайт в секунду", "uk": "гігабайт на секунду",
        "ja": "ギガバイト毎秒", "zh": "吉字节每秒",
    },
    "Mb/s": {
        "en": "megabits per second", "pl": "megabitów na sekundę", "de": "Megabit pro Sekunde",
        "fr": "mégabits par seconde", "it": "megabit al secondo", "es": "megabits por segundo",
        "pt": "megabits por segundo", "ru": "мегабит в секунду", "uk": "мегабіт на секунду",
        "ja": "メガビット毎秒", "zh": "兆比特每秒",
    },
    "24/7": {
        "en": "twenty four seven", "pl": "24 na 7", "de": "rund um die Uhr", "fr": "24 heures sur 24",
        "it": "24 ore su 24", "es": "24 horas", "pt": "24 por 7", "ru": "24 на 7", "uk": "24 на 7",
        "ja": "年中無休", "zh": "全天候",
    },
    "n/a": {
        "en": "not applicable", "pl": "nie dotyczy", "de": "nicht zutreffend", "fr": "non applicable",
        "it": "non applicabile", "es": "no aplica", "pt": "não aplicável", "ru": "не применимо",
        "uk": "не застосовується", "ja": "該当なし", "zh": "不适用",
    },
    "on/off": {
        "en": "on off", "pl": "włącz wyłącz", "de": "ein aus", "fr": "marche arrêt", "it": "acceso spento",
        "es": "encendido apagado", "pt": "liga desliga", "ru": "вкл выкл", "uk": "увімк вимк", "ja": "オン オフ",
        "zh": "开关",
    },
    "i/o": {
        "en": "input output", "pl": "wejście wyjście", "de": "Eingabe Ausgabe", "fr": "entrée sortie",
        "it": "ingresso uscita", "es": "entrada salida", "pt": "entrada saída", "ru": "ввод вывод",
        "uk": "введення виведення", "ja": "入出力", "zh": "输入输出",
    },
    "read/write": {
        "en": "read and write", "pl": "odczyt i zapis", "de": "Lesen und Schreiben", "fr": "lecture et écriture",
        "it": "lettura e scrittura", "es": "lectura y escritura", "pt": "leitura e escrita", "ru": "чтение и запись",
        "uk": "читання і запис", "ja": "読み書き", "zh": "读写",
    },
    "q/a": {
        "en": "Q and A", "pl": "pytania i odpowiedzi", "de": "Fragen und Antworten", "fr": "questions réponses",
        "it": "domande e risposte", "es": "preguntas y respuestas", "pt": "perguntas e respostas",
        "ru": "вопросы и ответы", "uk": "питання й відповіді", "ja": "質疑応答", "zh": "问答",
    },
    "w/o": {"*": "without"},
    "c/o": {"*": "care of"},
    "s/he": {"*": "she or he"},
    "b/d": {"pl": "brak danych"},
    "n/d": {"pl": "nie dotyczy"},
    "w/w": {"pl": "wyżej wymienione"},
    "p/o": {"pl": "pełniący obowiązki"},
}

# Spójnik dla zapasowej reguły „słowo/słowo” („tak/nie” → „tak lub nie”).
OR_WORDS = {
    "en": "or", "pl": "lub", "de": "oder", "fr": "ou", "it": "o", "es": "o", "pt": "ou", "ru": "или", "uk": "або",
    "ja": "または", "zh": "或",
}
# „1/2” po słowie z PART_WORDS: „1 z 2”; po słowie z SCORE_WORDS: „8 na 10”; po RATIO_WORDS i przy dużych liczbach: „16 na 9”.
PART_PHRASES = {
    "en": "{a} of {b}", "pl": "{a} z {b}", "de": "{a} von {b}", "fr": "{a} sur {b}", "it": "{a} di {b}",
    "es": "{a} de {b}", "pt": "{a} de {b}", "ru": "{a} из {b}", "uk": "{a} з {b}", "ja": "{b}中{a}", "zh": "{b}中的第{a}",
}
SCORE_PHRASES = {
    "en": "{a} out of {b}", "pl": "{a} na {b}", "de": "{a} von {b}", "fr": "{a} sur {b}", "it": "{a} su {b}",
    "es": "{a} de {b}", "pt": "{a} de {b}", "ru": "{a} из {b}", "uk": "{a} з {b}", "ja": "{b}点中{a}点",
    "zh": "{b}分中的{a}分",
}
RATIO_PHRASES = {
    "en": "{a} by {b}", "pl": "{a} na {b}", "de": "{a} zu {b}", "fr": "{a} sur {b}", "it": "{a} su {b}",
    "es": "{a} por {b}", "pt": "{a} por {b}", "ru": "{a} на {b}", "uk": "{a} на {b}", "ja": "{a}対{b}", "zh": "{a}比{b}",
}
# „100 zł/h”: jednostka po ukośniku czytana „na godzinę”; skróty rozwijane na słowa w języku tekstu.
PER_PHRASES = {
    "en": "{a} per {b}", "pl": "{a} na {b}", "de": "{a} pro {b}", "fr": "{a} par {b}", "it": "{a} a {b}",
    "es": "{a} por {b}", "pt": "{a} por {b}", "ru": "{a} в {b}", "uk": "{a} на {b}", "ja": "{b}あたり{a}", "zh": "每{b}{a}",
}
PER_UNITS = {
    "en": {"h": "hour", "hr": "hour", "hour": "hour", "min": "minute", "s": "second", "day": "day", "d": "day",
           "week": "week", "wk": "week", "month": "month", "mo": "month", "year": "year", "yr": "year",
           "night": "night", "person": "person", "pcs": "piece", "piece": "piece", "kg": "kilogram",
           "km": "kilometer", "m": "meter", "l": "liter"},
    "pl": {"h": "godzinę", "godz": "godzinę", "godzina": "godzinę", "godzinę": "godzinę", "min": "minutę",
           "s": "sekundę", "dzień": "dzień", "doba": "dobę", "dobę": "dobę", "tydz": "tydzień", "tydzień": "tydzień",
           "mies": "miesiąc", "msc": "miesiąc", "miesiąc": "miesiąc", "rok": "rok", "noc": "noc", "os": "osobę",
           "osoba": "osobę", "osobę": "osobę", "szt": "sztukę", "sztuka": "sztukę", "sztukę": "sztukę",
           "kg": "kilogram", "km": "kilometr", "m": "metr", "l": "litr", "m2": "metr kwadratowy"},
    "de": {"h": "Stunde", "std": "Stunde", "stunde": "Stunde", "min": "Minute", "s": "Sekunde", "tag": "Tag",
           "monat": "Monat", "jahr": "Jahr", "kg": "Kilogramm", "km": "Kilometer", "m": "Meter", "l": "Liter",
           "stk": "Stück", "person": "Person", "nacht": "Nacht"},
    "fr": {"h": "heure", "heure": "heure", "min": "minute", "s": "seconde", "jour": "jour", "mois": "mois",
           "an": "an", "kg": "kilo", "km": "kilomètre", "m": "mètre", "l": "litre", "nuit": "nuit", "personne": "personne"},
    "it": {"h": "ora", "ora": "ora", "min": "minuto", "s": "secondo", "giorno": "giorno", "mese": "mese",
           "anno": "anno", "kg": "chilo", "km": "chilometro", "m": "metro", "l": "litro", "notte": "notte"},
    "es": {"h": "hora", "hora": "hora", "min": "minuto", "s": "segundo", "día": "día", "mes": "mes", "año": "año",
           "kg": "kilo", "km": "kilómetro", "m": "metro", "l": "litro", "noche": "noche", "persona": "persona"},
    "pt": {"h": "hora", "hora": "hora", "min": "minuto", "s": "segundo", "dia": "dia", "mês": "mês", "ano": "ano",
           "kg": "quilo", "km": "quilômetro", "m": "metro", "l": "litro", "noite": "noite", "pessoa": "pessoa"},
    "ru": {"ч": "час", "час": "час", "мин": "минуту", "с": "секунду", "сек": "секунду", "день": "день",
           "сутки": "сутки", "мес": "месяц", "месяц": "месяц", "год": "год", "кг": "килограмм", "км": "километр",
           "м": "метр", "л": "литр", "шт": "штуку", "чел": "человека"},
    "uk": {"год": "годину", "година": "годину", "хв": "хвилину", "с": "секунду", "день": "день", "добу": "добу",
           "міс": "місяць", "місяць": "місяць", "рік": "рік", "кг": "кілограм", "км": "кілометр", "м": "метр",
           "л": "літр", "шт": "штуку"},
    "ja": {"h": "時間", "時間": "時間", "min": "分", "日": "日", "月": "月", "年": "年", "kg": "キロ", "km": "キロ",
           "人": "人"},
    "zh": {"h": "小时", "小时": "小时", "min": "分钟", "天": "天", "月": "月", "年": "年", "kg": "公斤", "km": "公里",
           "人": "人"},
}
# Słowa przed „1/2”, po których to nie ułamek, tylko „1 z 2” (strona, krok, część…).
PART_WORDS = {
    "strona", "stronie", "krok", "kroku", "część", "części", "etap", "etapie", "odcinek", "odcinku", "rozdział",
    "rozdziale", "slajd", "slajdzie", "sekcja", "sekcji", "pytanie", "pytaniu", "zadanie", "zadaniu", "tom", "plik",
    "pliku", "punkt", "punkcie", "faza", "fazie", "runda", "rundzie",
    "page", "step", "part", "slide", "chapter", "episode", "section", "question", "task", "file", "phase", "round",
    "seite", "schritt", "teil", "kapitel", "folge", "abschnitt", "frage", "aufgabe", "datei", "runde",
    "étape", "partie", "chapitre", "épisode", "fichier", "manche",
    "pagina", "passo", "parte", "capitolo", "episodio", "sezione", "domanda",
    "página", "paso", "capítulo", "sección", "pregunta", "archivo", "ronda",
    "passo", "seção", "pergunta", "arquivo",
    "страница", "странице", "шаг", "часть", "глава", "серия", "раздел", "вопрос", "задача", "файл", "этап", "раунд",
    "сторінка", "сторінці", "крок", "частина", "розділ", "серія", "питання", "завдання", "етап",
}
# Słowa przed „8/10”, po których to ocena: „8 na 10”.
SCORE_WORDS = {
    "ocena", "ocenę", "oceną", "wynik", "wynikiem", "punkty", "punktów", "gwiazdki", "gwiazdek", "ocenił", "oceniam",
    "score", "rating", "rated", "points", "stars", "grade", "note", "bewertung", "punkte", "sterne", "voto",
    "punteggio", "puntuación", "nota", "pontuação", "оценка", "баллов", "рейтинг", "оцінка", "балів",
}
# Słowa przed „16/9”, po których to proporcja: „16 na 9”.
RATIO_WORDS = {
    "proporcje", "proporcja", "proporcjach", "format", "formacie", "rozdzielczość", "rozdzielczości", "stosunek",
    "ratio", "aspect", "resolution", "verhältnis", "auflösung", "formato", "résolution", "rapport", "risoluzione",
    "resolución", "resolução", "соотношение", "разрешение", "формат", "співвідношення", "роздільність",
}
# Nazwy miesięcy: mianownik („grudzień 2025”) i - gdzie inny - dopełniacz do dat („1 lutego 2026”).
MONTHS = {
    "en": "January February March April May June July August September October November December",
    "pl": "styczeń luty marzec kwiecień maj czerwiec lipiec sierpień wrzesień październik listopad grudzień",
    "de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember",
    "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre",
    "it": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre",
    "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre",
    "pt": "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro",
    "ru": "январь февраль март апрель май июнь июль август сентябрь октябрь ноябрь декабрь",
    "uk": "січень лютий березень квітень травень червень липень серпень вересень жовтень листопад грудень",
}
MONTHS_GENITIVE = {
    "pl": "stycznia lutego marca kwietnia maja czerwca lipca sierpnia września października listopada grudnia",
    "ru": "января февраля марта апреля мая июня июля августа сентября октября ноября декабря",
    "uk": "січня лютого березня квітня травня червня липня серпня вересня жовтня листопада грудня",
}
# Języki, w których data „01/02/2026” to miesiąc/dzień (USA); pozostałe: dzień/miesiąc.
MONTH_FIRST_LANGUAGES = {"en"}

# Ułamki zapisane jednym znakiem.
UNICODE_FRACTIONS = {"½": "1/2", "⅓": "1/3", "⅔": "2/3", "¼": "1/4", "¾": "3/4", "⅕": "1/5", "⅛": "1/8"}
# Znane proporcje ekranu: bez słowa „format” przed nimi i tak czytane „16 na 9”, nie jako ułamek.
KNOWN_RATIOS = {(16, 9), (4, 3), (21, 9), (16, 10), (32, 9), (3, 2), (5, 4), (9, 16)}
# Największy mianownik czytany jako ułamek (większe, np. 1920/1080, to proporcja).
MAX_FRACTION_DENOMINATOR = 100

# Zapis z ukośnikiem: człony bez spacji, bez „/” na początku (to ścieżki) i poza adresami.
SLASH_TOKEN = re.compile(r"(?<![\w/@.:-])[\w%€$+'’-]+(?:\.)?(?:/[\w%€$+'’-]+(?:\.)?)+(?![\w/])")
# Część członu, która oznacza ścieżkę lub plik: kropka w środku albo podkreślenie.
PATHLIKE_PART = re.compile(r"_|\.\w")

# endregion


# region Liczby


def languageCode(language):
    """Kod języka bez regionu („pl_PL” → „pl”); brak języka = angielski."""
    return (language or "en").split("_")[0]


def numberWords(number, code, to="cardinal"):
    """Liczba słownie przez num2words; bez biblioteki albo przy błędzie - cyframi."""
    if num2words is None:
        return str(number)
    try:
        return num2words(number, lang=code, to=to).replace("-", " ")
    except (NotImplementedError, OverflowError, ValueError, TypeError):
        return str(number)


def ordinalWords(number, code):
    """Liczebnik porządkowy słownie albo None, gdy num2words go nie zna."""
    if num2words is None:
        return None
    try:
        return num2words(number, lang=code, to="ordinal").replace("-", " ")
    except (NotImplementedError, OverflowError, ValueError, TypeError):
        return None


def polishOrdinal(word, form):
    """Odmienia polski liczebnik porządkowy: sg = „druga”, pl = „drugie”, gen = „drugich”."""
    if word.endswith(("gi", "ki")):
        stem = word[:-1]
        return {"sg": stem + "a", "pl": stem + "ie", "gen": stem + "ich"}[form]
    if word.endswith("i"):
        stem = word[:-1]
        return {"sg": stem + "ia", "pl": stem + "ie", "gen": stem + "ich"}[form]
    if word.endswith("y"):
        stem = word[:-1]
        return {"sg": stem + "a", "pl": stem + "e", "gen": stem + "ych"}[form]
    return word


def eastSlavicOrdinal(word, form, code):
    """Odmienia rosyjski/ukraiński liczebnik porządkowy: sg = „вторая/друга”, gen = „вторых/других”."""
    if code == "ru":
        if word == "третий":
            return "третья" if form == "sg" else "третьих"
        if word.endswith(("ой", "ый", "ий")):
            return word[:-2] + ("ая" if form == "sg" else "ых")
    else:
        if word == "третій":
            return "третя" if form == "sg" else "третіх"
        if word.endswith("ий"):
            return word[:-2] + ("а" if form == "sg" else "их")
    return word


def femaleNumerator(words, number, code):
    """Licznik w rodzaju żeńskim („jedna”, „dwie”, „одна”, „две”, „дві”) - tak jak „część” ułamka."""
    parts = words.split(" ")
    last = parts[-1]
    if number % 10 == 1 and number % 100 != 11:
        last = {"pl": "jedna" if number == 1 else last, "ru": "одна", "uk": "одна"}.get(code, last)
    elif number % 10 == 2 and number % 100 != 12:
        last = {"pl": "dwie", "ru": "две", "uk": "дві"}.get(code, last)
    return " ".join(parts[:-1] + [last])


def fractionWords(numerator, denominator, code):
    """Ułamek słownie w języku tekstu („jedna druga”, „three quarters”); None, gdy nie da się go zbudować."""
    if code == "ja":
        return f"{denominator}分の{numerator}"
    if code == "zh":
        return f"{denominator}分之{numerator}"
    top = numberWords(numerator, code)
    isOne = numerator == 1
    if code == "pl":
        ordinal = ordinalWords(denominator, code)
        if ordinal is None:
            return None
        if isOne:
            form = "sg"
        elif numerator % 10 in (2, 3, 4) and numerator % 100 not in (12, 13, 14):
            form = "pl"
        else:
            form = "gen"
        bottom = " ".join(polishOrdinal(w, form) for w in ordinal.split(" "))
        return f"{femaleNumerator(top, numerator, code)} {bottom}"
    if code in ("ru", "uk"):
        ordinal = ordinalWords(denominator, code)
        if ordinal is None:
            return None
        form = "sg" if numerator % 10 == 1 and numerator % 100 != 11 else "gen"
        bottom = " ".join(eastSlavicOrdinal(w, form, code) for w in ordinal.split(" "))
        return f"{femaleNumerator(top, numerator, code)} {bottom}"
    if code == "en":
        special = {2: ("half", "halves"), 4: ("quarter", "quarters")}
        if denominator in special:
            bottom = special[denominator][0 if isOne else 1]
        else:
            ordinal = ordinalWords(denominator, code)
            if ordinal is None:
                return None
            bottom = ordinal if isOne else ordinal + "s"
        return f"{top} {bottom}"
    if code == "de":
        top = "ein" if isOne else top
        if denominator == 2:
            return f"{top} halb" if isOne else f"{top} Halbe"
        ordinal = ordinalWords(denominator, code)
        if ordinal is None:
            return None
        bottom = ordinal.replace(" ", "")
        bottom = (bottom[:-1] if bottom.endswith("e") else bottom) + "el"
        return f"{top} {bottom[:1].upper()}{bottom[1:]}"
    if code == "fr":
        special = {2: "demi", 3: "tiers", 4: "quart"}
        bottom = special.get(denominator) or ordinalWords(denominator, code)
        if bottom is None:
            return None
        if not isOne and not bottom.endswith("s"):
            bottom += "s"
        return f"{top} {bottom}"
    if code == "it":
        top = "un" if isOne else top
        bottom = "mezzo" if denominator == 2 else ordinalWords(denominator, code)
        if bottom is None:
            return None
        if not isOne and bottom.endswith("o"):
            bottom = bottom[:-1] + "i"
        return f"{top} {bottom}"
    if code in ("es", "pt"):
        if code == "es":
            top = "un" if isOne else top
            special = {2: "medio", 3: "tercio", 100: "centésimo", 1000: "milésimo"}
        else:
            special = {2: "meio", 3: "terço", 100: "centésimo", 1000: "milésimo"}
        if denominator in special:
            bottom = special[denominator]
        elif denominator <= 10:
            bottom = ordinalWords(denominator, code)
            if bottom is None:
                return None
        elif code == "es":
            bottom = numberWords(denominator, code).replace(" ", "") + "avo"
        else:
            return f"{top} {numberWords(denominator, code)} avos"
        return f"{top} {bottom if isOne else bottom + 's'}"
    return None


# endregion


# region Daty


def monthName(month, code, genitive=False):
    """Nazwa miesiąca (1-12) w języku tekstu; dopełniacz tylko tam, gdzie się różni."""
    names = (MONTHS_GENITIVE.get(code) if genitive else None) or MONTHS.get(code) or MONTHS["en"]
    return names.split(" ")[month - 1]


def dayWords(day, code):
    """Dzień miesiąca tak, jak się go mówi w dacie („pierwszego”, „first”, „erster”, „premier”, „первое”)."""
    ordinal = ordinalWords(day, code)
    if code == "pl" and ordinal:
        return " ".join(w + "ego" if w.endswith("i") else w[:-1] + "ego" if w.endswith("y") else w for w in ordinal.split(" "))
    if code == "ru" and ordinal:
        words = ordinal.split(" ")
        last = words[-1]
        last = "третье" if last == "третий" else last[:-2] + "ое" if last.endswith(("ый", "ой")) else last
        return " ".join(words[:-1] + [last])
    if code == "uk" and ordinal:
        words = ordinal.split(" ")
        last = words[-1]
        last = "третє" if last == "третій" else last[:-2] + "е" if last.endswith("ий") else last
        return " ".join(words[:-1] + [last])
    if code == "en" and ordinal:
        return ordinal
    if code == "de" and ordinal:
        return ordinal.replace(" ", "") + "r"
    if code == "fr":
        return "premier" if day == 1 else numberWords(day, code)
    if code == "it":
        return "primo" if day == 1 else numberWords(day, code)
    if code == "pt":
        return "primeiro" if day == 1 else numberWords(day, code)
    return numberWords(day, code)


def dateWords(day, month, year, code):
    """Pełna data słownie w szyku języka („pierwszego lutego 2026”, „February first, 2026”); rok cyframi."""
    if code in ("ja", "zh"):
        return f"{year}年{month}月{day}日"
    spokenDay = dayWords(day, code)
    if code == "en":
        return f"{monthName(month, code)} {spokenDay}, {year}"
    if code in ("es", "pt"):
        return f"{spokenDay} de {monthName(month, code)} de {year}"
    return f"{spokenDay} {monthName(month, code, genitive=True)} {year}"


def monthYearWords(month, year, code):
    """Miesiąc i rok („grudzień 2025”, „December 2025”)."""
    if code in ("ja", "zh"):
        return f"{year}年{month}月"
    if code in ("es", "pt"):
        return f"{monthName(month, code)} de {year}"
    return f"{monthName(month, code)} {year}"


def speakDate(parts, code):
    """„01/02/2026” jako data: kolejność dzień/miesiąc z liczb (dzień > 12) albo z języka; None, gdy to nie data."""
    if len(parts[2]) != 4:
        return None
    a, b, year = (int(p) for p in parts)
    if a > 12 and b <= 12:
        day, month = a, b
    elif b > 12 and a <= 12:
        day, month = b, a
    elif code in MONTH_FIRST_LANGUAGES:
        day, month = b, a
    else:
        day, month = a, b
    if not (1 <= day <= 31 and 1 <= month <= 12):
        return None
    return dateWords(day, month, year, code)


# endregion


# region Ukośniki


def previousWord(text, position):
    """Słowo tuż przed pozycją w tekście (małymi literami, bez interpunkcji)."""
    words = re.findall(r"[^\W\d_]+", text[max(0, position - 40):position])
    return words[-1].lower() if words else ""


def speakNumbers(first, second, before, code):
    """„a/b” z samych liczb: ułamek albo „1 z 2” / „8 na 10” / „16 na 9” zależnie od słowa przed i wielkości."""
    if 1 <= int(first) <= 12 and len(second) == 4 and 1900 <= int(second) <= 2100:
        # Miesiąc i rok („12/2025” → „grudzień 2025”).
        return monthYearWords(int(first), int(second), code)
    if first.startswith("0") or second.startswith("0"):
        return f"{first} {second}"
    a, b = int(first), int(second)
    if before in PART_WORDS:
        return PART_PHRASES.get(code, PART_PHRASES["en"]).format(a=a, b=b)
    if before in SCORE_WORDS:
        return SCORE_PHRASES.get(code, SCORE_PHRASES["en"]).format(a=a, b=b)
    if before in RATIO_WORDS or (a, b) in KNOWN_RATIOS or b < 2 or (b > MAX_FRACTION_DENOMINATOR and b != 1000) or a >= 1000:
        return RATIO_PHRASES.get(code, RATIO_PHRASES["en"]).format(a=a, b=b)
    return fractionWords(a, b, code) or RATIO_PHRASES.get(code, RATIO_PHRASES["en"]).format(a=a, b=b)


def speakSlashToken(token, before, code):
    """Jeden zapis z ukośnikiem po polsku (albo w języku tekstu); None = zostawić bez zmian (np. ścieżka)."""
    terms = SLASH_TERMS.get(token) or SLASH_TERMS.get(token.lower())
    if terms:
        spoken = terms.get(code) or terms.get("*")
        if spoken:
            return spoken
    parts = token.split("/")
    if any(PATHLIKE_PART.search(p.rstrip(".")) for p in parts):
        return None
    parts = [p.rstrip(".") for p in parts]
    if all(p.isdigit() for p in parts):
        if len(parts) == 2:
            return speakNumbers(parts[0], parts[1], before, code)
        if len(parts) == 3:
            date = speakDate(parts, code)
            if date:
                return date
        return " ".join(parts)
    units = PER_UNITS.get(code, {})
    if len(parts) == 2 and parts[1].lower() in units:
        return PER_PHRASES.get(code, PER_PHRASES["en"]).format(a=parts[0], b=units[parts[1].lower()])
    if all(p.isupper() or (p.isalnum() and p.upper() == p) for p in parts):
        # Skróty wielkimi literami (CI/CD, UI/UX, A/B): czytane jeden po drugim.
        return " ".join(parts)
    if all(re.search(r"[^\W\d_]", p) for p in parts):
        conjunction = OR_WORDS.get(code, OR_WORDS["en"])
        return f"{', '.join(parts[:-1])} {conjunction} {parts[-1]}"
    return " ".join(parts)


def speakSlashes(text, language):
    """Zamienia zapisy z ukośnikiem w tekście na słowa; kod w `…` i ścieżki zostają dla dalszej obróbki."""
    if not language:
        return text
    code = languageCode(language)
    for char, fraction in UNICODE_FRACTIONS.items():
        text = text.replace(char, " " + fraction)

    def replace(match):
        raw = match.group(0)
        token = raw.rstrip(".") if not SLASH_TERMS.get(raw.lower()) else raw
        before = previousWord(match.string, match.start())
        spoken = speakSlashToken(token, before, code)
        if spoken is None:
            return raw
        first = spoken.split(" ", 1)
        if len(first) == 2 and before and before[:6] == first[0].lower()[:6]:
            # „protokół TCP/IP” → bez powtórzonego „protokół”.
            spoken = first[1]
        tail = raw[len(token):]
        following = match.string[match.end():match.end() + 2].strip()
        if tail and following[:1] in (",", ";", ":") or following[:1].islower():
            # Kropka skrótu („zł/mies.”) w środku zdania nie jest końcem zdania.
            tail = ""
        return spoken + tail

    pieces = re.split(r"(`[^`]*`)", text)
    return "".join(p if p.startswith("`") else SLASH_TOKEN.sub(replace, p) for p in pieces)


# endregion