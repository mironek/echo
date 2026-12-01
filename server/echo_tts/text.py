"""Przygotowanie tekstu do czytania: czyszczenie Markdownu i podział na sekcje."""
import re

from .spokenforeign import CODE_END, CODE_START, markEnglish, stripMarkers
from .spokenlinks import hideLinks, markdownLink, restoreLinks
from .spokenpaths import speakPaths
from .spokenslashes import speakSlashes

# Każdy akapit, nagłówek, punkt listy i wiersz tabeli to osobna sekcja, niezależnie od długości. Dłuższe niż
# MAX_CHUNK_CHARS (ok. 4 linie w oknie czatu) są dzielone po zdaniach na możliwie równe części.
MAX_CHUNK_CHARS = 400
# Długość klucza bloku (początek tekstu) wysyłanego do moda; mod porównuje początki swoich bloków.
BLOCK_KEY_CHARS = 80


def cleanMarkdown(text, pathMode="literal", language=None, linkMode="off", announceLinks=True, englishWords=False):
    """Zamienia odpowiedź w Markdownie na zwykły tekst do czytania (bez bloków kodu i adresów linków).

    pathMode, linkMode i language: jak czytać ścieżki plików (spokenpaths.py) i linki (spokenlinks.py);
    domyślnie ścieżki bez zmian, a linki pominięte (tak liczy się język tekstu).
    announceLinks: czy klikalny link dostaje zapowiedź „link do”.
    englishWords: czy angielskie słowa czytać angielską wymową (spokenforeign.py; tylko polski głos).
    """
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"```.*$", " ", text, flags=re.S)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", lambda m: markdownLink(m, linkMode, language, announceLinks), text)
    # Adres w nawiasach ostrych <https://…> też jest klikalny: zostaje sam adres.
    text = re.sub(r"<(https?://[^\s>]+)>", r"\1", text)
    # Linki są schowane pod znacznikami, żeby obróbka ścieżek i Markdownu ich nie zmieniła.
    text, links = hideLinks(text, linkMode, language, announceLinks)
    # Ukośniki (ułamki, TCP/IP, „tak/nie”) przed zdjęciem `…`: kod w znacznikach zostaje dla ścieżek.
    text = speakSlashes(text, language)
    # Kod w `…`: przy angielskiej wymowie zostają znaczniki, bo słowa z kodu czytamy po angielsku.
    text = re.sub(r"`([^`]*)`", (CODE_START + r"\1" + CODE_END) if englishWords else r"\1", text)
    text = speakPaths(text, pathMode, language)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"^\s{0,3}#{1,6}\s*(.*)$", r"\1.", text, flags=re.M)
    text = re.sub(r"^\s*[-*+]\s+", "", text, flags=re.M)
    text = re.sub(r"^\s*>\s?", "", text, flags=re.M)
    # Tabele: wiersz separatora znika, kreski między komórkami stają się przecinkami.
    text = re.sub(r"^[ \t]*\|?[ \t:|-]+\|[ \t:|-]*\n?", "", text, flags=re.M)
    text = re.sub(r"^[ \t]*-{3,}[ \t]*$", "", text, flags=re.M)
    text = re.sub(r"^[ \t]*\|(.*?)\|?[ \t]*$", r"\1", text, flags=re.M)
    text = re.sub(r"[ \t]*\|[ \t]*", ", ", text)
    text = re.sub(r"\*\*|__|~~|\*", "", text)
    text = re.sub(r"[→←↔⇒]", ", ", text)
    if englishWords:
        text = markEnglish(text, language)
        # Opisy linków też (adresy czytane dosłownie zostają bez zmian).
        links = [link if re.search(r"https?://|www\.", link) else markEnglish(link, language) for link in links]
    text = stripMarkers(restoreLinks(text, links))
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


# Linie, od których zaczyna się nowy blok (te same wzorce co w hooks/readingMarker.ts).
HEADING_LINE = re.compile(r"^\s{0,3}#{1,6}\s")
LIST_ITEM_LINE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
TABLE_ROW_LINE = re.compile(r"^\s*\|")
TABLE_SEPARATOR_LINE = re.compile(r"^\s*\|?[\s:|]*-[\s:|-]*$")


def splitBlocks(markdown):
    """Dzieli Markdown na bloki: akapity (po pustych liniach), każdy nagłówek, każdy punkt listy (także
    zagnieżdżony) i każdy wiersz tabeli (wiersz separatora zostaje przy nagłówku tabeli); blok kodu ``` w całości.

    Ten sam podział robi mod (hooks/readingMarker.ts), żeby wskazać czytany fragment w odpowiedzi.
    """
    blocks, current, isInFence = [], [], False

    def flush():
        """Zamyka bieżący blok."""
        if current:
            blocks.append("\n".join(current))
            current.clear()

    for line in markdown.split("\n"):
        if isInFence:
            current.append(line)
            if line.strip().startswith("```"):
                isInFence = False
                flush()
            continue
        if not line.strip():
            flush()
            continue
        isTableBlock = bool(current) and bool(TABLE_ROW_LINE.match(current[0]))
        if HEADING_LINE.match(line):
            flush()
            blocks.append(line)
            continue
        if isTableBlock and TABLE_SEPARATOR_LINE.match(line) and "|" in line:
            current.append(line)
            continue
        if LIST_ITEM_LINE.match(line) or TABLE_ROW_LINE.match(line) or isTableBlock:
            flush()
        current.append(line)
        if line.strip().startswith("```"):
            isInFence = True
    flush()
    return blocks


def blockKey(block):
    """Klucz bloku dla moda: początek tekstu z pojedynczymi spacjami (mod sprawdza, czy jego blok tak się zaczyna)."""
    return " ".join(block.split())[:BLOCK_KEY_CHARS]


def paragraphLines(paragraph):
    """Akapit oczyszczonego tekstu jako jedno zdanie-ciąg: każda linia kończy się znakiem końca zdania."""
    lines = []
    for line in paragraph.split("\n"):
        line = line.strip().rstrip(",;").strip()
        if not line:
            continue
        if not re.search(r"[.!?:。！？…]$", line):
            line += "."
        lines.append(line)
    return " ".join(lines)


def splitLongParagraph(paragraph):
    """Dzieli za długi akapit po zdaniach na tyle możliwie równych części, ile trzeba, żeby żadna nie przekroczyła
    MAX_CHUNK_CHARS (np. 600 znaków → dwie po ok. 300, a nie 400 + 200). Zdanie dłuższe od limitu zostaje całe."""
    if len(paragraph) <= MAX_CHUNK_CHARS:
        return [paragraph]
    sentences = [s for s in re.split(r"(?<=[.!?。！？…])\s+|(?<=[。！？])", paragraph) if s]
    target = len(paragraph) / -(-len(paragraph) // MAX_CHUNK_CHARS)
    parts, current = [], ""
    for sentence in sentences:
        candidate = (current + " " + sentence).strip()
        # Cięcie przed zdaniem, gdy część przekroczyłaby limit albo bez tego zdania jest bliżej docelowej długości.
        isCloserWithout = abs(len(current) - target) <= abs(len(candidate) - target)
        if current and (len(candidate) > MAX_CHUNK_CHARS or isCloserWithout):
            parts.append(current)
            current = sentence
        else:
            current = candidate
    if current:
        parts.append(current)
    return parts


def joinSections(paragraphs):
    """Z akapitów (tekst, klucze bloków) robi sekcje: każdy akapit osobno, za długie podzielone po zdaniach
    (wszystkie części mają klucz tego samego bloku)."""
    return [(part, list(keys)) for paragraph, keys in paragraphs for part in splitLongParagraph(paragraph)]


def splitIntoChunks(text):
    """Dzieli oczyszczony tekst na sekcje po akapitach (bez informacji, z których bloków pochodzą)."""
    paragraphs = [(paragraphLines(p), []) for p in re.split(r"\n\s*\n", text)]
    return [section for section, _ in joinSections([p for p in paragraphs if p[0]])]


def buildSections(markdown, clean):
    """Sekcje jednej wiadomości z kluczami bloków Markdownu, z których powstały (do wskaźnika czytania).

    clean: funkcja czyszcząca blok do czytania (np. Speaker.spokenText).
    """
    paragraphs = []
    for block in splitBlocks(markdown):
        key = blockKey(block)
        for paragraph in re.split(r"\n\s*\n", clean(block)):
            joined = paragraphLines(paragraph)
            if joined:
                paragraphs.append((joined, [key]))
    return joinSections(paragraphs)
