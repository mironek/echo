"""Czytanie linków internetowych: dosłownie, opisowo (co to jest i gdzie) albo sama nazwa.

Link klikalny (z http/https albo link Markdown) dostaje zapowiedź „link do” (gdy włączona), zwykły tekst (www.…) - nie.
"""
import re
from urllib.parse import unquote, urlsplit

from .spokenpaths import splitFileName

# region Ustawienia

LINK_MODES = ("literal", "descriptive", "nameOnly")
DEFAULT_LINK_MODE = "descriptive"

# Zapowiedź klikalnego linku (ustawienie „Rozpoznawaj hiperlink”), w języku czytanego tekstu; brak języka = angielski.
LINK_PREFIXES = {
    "en": "link to", "pl": "link do", "de": "Link zu", "fr": "lien vers", "it": "link a", "es": "enlace a",
    "pt": "link para", "ru": "ссылка на", "uk": "посилання на", "ja": "リンク", "zh": "链接",
}
# Odmiana pierwszego słowa opisu po zapowiedzi („link do strony”, „ссылка на страницу”).
LINK_PREFIX_FORMS = {
    "pl": {
        "strona": "strony", "plik": "pliku", "zgłoszenie": "zgłoszenia", "profil": "profilu", "kanał": "kanału",
        "playlista": "playlisty", "wątek": "wątku", "pytanie": "pytania", "artykuł": "artykułu", "pakiet": "pakietu",
        "wpis": "wpisu",
    },
    "ru": {"страница": "страницу", "тема": "тему", "статья": "статью", "задача": "задачу"},
    "uk": {"сторінка": "сторінку", "тема": "тему", "стаття": "статтю", "задача": "задачу"},
}

# Opisy rodzajów linków: (tryb opisowy, tryb „tylko nazwa”); None = ten sam tekst w obu trybach.
# {host} - domena albo nazwa serwisu, {name} - czytelna nazwa, {ext} - rozszerzenie, {user}/{repo} - z adresu.
LINK_TEMPLATES = {
    "en": {
        "site": ("website {host}", None),
        "page": ("page {name} on {host}", "page {name}"),
        "webFile": ("{ext} page {name} on {host}", "{ext} file {name}"),
        "file": ("{ext} file {name} on {host}", "{ext} file {name}"),
        "repo": ("repository {repo} by {user}", "repository {repo}"),
        "repoFile": ("file {name} in repository {repo}", "file {name}"),
        "issue": ("issue in repository {repo}", None),
        "pull": ("pull request in repository {repo}", None),
        "profile": ("profile {user} on {host}", "profile {user}"),
        "video": ("video on {host}", None),
        "channel": ("channel {name} on {host}", "channel {name}"),
        "playlist": ("playlist on {host}", None),
        "thread": ("thread {name} on {host}", "thread {name}"),
        "question": ("question {name} on {host}", "question {name}"),
        "article": ("article {name} on {host}", "article {name}"),
        "package": ("package {name} on {host}", "package {name}"),
        "post": ("post by {user} on {host}", "post by {user}"),
    },
    "pl": {
        "site": ("strona {host}", None),
        "page": ("strona {name} na {host}", "strona {name}"),
        "webFile": ("strona {ext} {name} na {host}", "plik {ext} {name}"),
        "file": ("plik {ext} {name} na {host}", "plik {ext} {name}"),
        "repo": ("repozytorium {repo} użytkownika {user}", "repozytorium {repo}"),
        "repoFile": ("plik {name} w repozytorium {repo}", "plik {name}"),
        "issue": ("zgłoszenie w repozytorium {repo}", None),
        "pull": ("pull request w repozytorium {repo}", None),
        "profile": ("profil {user} na {host}", "profil {user}"),
        "video": ("wideo na {host}", None),
        "channel": ("kanał {name} na {host}", "kanał {name}"),
        "playlist": ("playlista na {host}", None),
        "thread": ("wątek {name} na {host}", "wątek {name}"),
        "question": ("pytanie {name} na {host}", "pytanie {name}"),
        "article": ("artykuł {name} na {host}", "artykuł {name}"),
        "package": ("pakiet {name} na {host}", "pakiet {name}"),
        "post": ("wpis użytkownika {user} na {host}", "wpis użytkownika {user}"),
    },
    "de": {
        "site": ("Webseite {host}", None),
        "page": ("Seite {name} auf {host}", "Seite {name}"),
        "webFile": ("{ext} Seite {name} auf {host}", "{ext} Datei {name}"),
        "file": ("{ext} Datei {name} auf {host}", "{ext} Datei {name}"),
        "repo": ("Repository {repo} von {user}", "Repository {repo}"),
        "repoFile": ("Datei {name} im Repository {repo}", "Datei {name}"),
        "issue": ("Issue im Repository {repo}", None),
        "pull": ("Pull Request im Repository {repo}", None),
        "profile": ("Profil {user} auf {host}", "Profil {user}"),
        "video": ("Video auf {host}", None),
        "channel": ("Kanal {name} auf {host}", "Kanal {name}"),
        "playlist": ("Playlist auf {host}", None),
        "thread": ("Thread {name} auf {host}", "Thread {name}"),
        "question": ("Frage {name} auf {host}", "Frage {name}"),
        "article": ("Artikel {name} auf {host}", "Artikel {name}"),
        "package": ("Paket {name} auf {host}", "Paket {name}"),
        "post": ("Beitrag von {user} auf {host}", "Beitrag von {user}"),
    },
    "fr": {
        "site": ("site {host}", None),
        "page": ("page {name} sur {host}", "page {name}"),
        "webFile": ("page {ext} {name} sur {host}", "fichier {ext} {name}"),
        "file": ("fichier {ext} {name} sur {host}", "fichier {ext} {name}"),
        "repo": ("dépôt {repo} de {user}", "dépôt {repo}"),
        "repoFile": ("fichier {name} dans le dépôt {repo}", "fichier {name}"),
        "issue": ("ticket dans le dépôt {repo}", None),
        "pull": ("pull request dans le dépôt {repo}", None),
        "profile": ("profil {user} sur {host}", "profil {user}"),
        "video": ("vidéo sur {host}", None),
        "channel": ("chaîne {name} sur {host}", "chaîne {name}"),
        "playlist": ("playlist sur {host}", None),
        "thread": ("discussion {name} sur {host}", "discussion {name}"),
        "question": ("question {name} sur {host}", "question {name}"),
        "article": ("article {name} sur {host}", "article {name}"),
        "package": ("paquet {name} sur {host}", "paquet {name}"),
        "post": ("publication de {user} sur {host}", "publication de {user}"),
    },
    "it": {
        "site": ("sito {host}", None),
        "page": ("pagina {name} su {host}", "pagina {name}"),
        "webFile": ("pagina {ext} {name} su {host}", "file {ext} {name}"),
        "file": ("file {ext} {name} su {host}", "file {ext} {name}"),
        "repo": ("repository {repo} di {user}", "repository {repo}"),
        "repoFile": ("file {name} nel repository {repo}", "file {name}"),
        "issue": ("segnalazione nel repository {repo}", None),
        "pull": ("pull request nel repository {repo}", None),
        "profile": ("profilo {user} su {host}", "profilo {user}"),
        "video": ("video su {host}", None),
        "channel": ("canale {name} su {host}", "canale {name}"),
        "playlist": ("playlist su {host}", None),
        "thread": ("discussione {name} su {host}", "discussione {name}"),
        "question": ("domanda {name} su {host}", "domanda {name}"),
        "article": ("articolo {name} su {host}", "articolo {name}"),
        "package": ("pacchetto {name} su {host}", "pacchetto {name}"),
        "post": ("post di {user} su {host}", "post di {user}"),
    },
    "es": {
        "site": ("sitio {host}", None),
        "page": ("página {name} en {host}", "página {name}"),
        "webFile": ("página {ext} {name} en {host}", "archivo {ext} {name}"),
        "file": ("archivo {ext} {name} en {host}", "archivo {ext} {name}"),
        "repo": ("repositorio {repo} de {user}", "repositorio {repo}"),
        "repoFile": ("archivo {name} en el repositorio {repo}", "archivo {name}"),
        "issue": ("incidencia en el repositorio {repo}", None),
        "pull": ("pull request en el repositorio {repo}", None),
        "profile": ("perfil {user} en {host}", "perfil {user}"),
        "video": ("vídeo en {host}", None),
        "channel": ("canal {name} en {host}", "canal {name}"),
        "playlist": ("lista de reproducción en {host}", None),
        "thread": ("hilo {name} en {host}", "hilo {name}"),
        "question": ("pregunta {name} en {host}", "pregunta {name}"),
        "article": ("artículo {name} en {host}", "artículo {name}"),
        "package": ("paquete {name} en {host}", "paquete {name}"),
        "post": ("publicación de {user} en {host}", "publicación de {user}"),
    },
    "pt": {
        "site": ("site {host}", None),
        "page": ("página {name} em {host}", "página {name}"),
        "webFile": ("página {ext} {name} em {host}", "arquivo {ext} {name}"),
        "file": ("arquivo {ext} {name} em {host}", "arquivo {ext} {name}"),
        "repo": ("repositório {repo} de {user}", "repositório {repo}"),
        "repoFile": ("arquivo {name} no repositório {repo}", "arquivo {name}"),
        "issue": ("issue no repositório {repo}", None),
        "pull": ("pull request no repositório {repo}", None),
        "profile": ("perfil {user} em {host}", "perfil {user}"),
        "video": ("vídeo em {host}", None),
        "channel": ("canal {name} em {host}", "canal {name}"),
        "playlist": ("playlist em {host}", None),
        "thread": ("tópico {name} em {host}", "tópico {name}"),
        "question": ("pergunta {name} em {host}", "pergunta {name}"),
        "article": ("artigo {name} em {host}", "artigo {name}"),
        "package": ("pacote {name} em {host}", "pacote {name}"),
        "post": ("publicação de {user} em {host}", "publicação de {user}"),
    },
    "ru": {
        "site": ("сайт {host}", None),
        "page": ("страница {name} на {host}", "страница {name}"),
        "webFile": ("страница {ext} {name} на {host}", "файл {ext} {name}"),
        "file": ("файл {ext} {name} на {host}", "файл {ext} {name}"),
        "repo": ("репозиторий {repo} пользователя {user}", "репозиторий {repo}"),
        "repoFile": ("файл {name} в репозитории {repo}", "файл {name}"),
        "issue": ("задача в репозитории {repo}", None),
        "pull": ("пул реквест в репозитории {repo}", None),
        "profile": ("профиль {user} на {host}", "профиль {user}"),
        "video": ("видео на {host}", None),
        "channel": ("канал {name} на {host}", "канал {name}"),
        "playlist": ("плейлист на {host}", None),
        "thread": ("тема {name} на {host}", "тема {name}"),
        "question": ("вопрос {name} на {host}", "вопрос {name}"),
        "article": ("статья {name} на {host}", "статья {name}"),
        "package": ("пакет {name} на {host}", "пакет {name}"),
        "post": ("пост пользователя {user} на {host}", "пост пользователя {user}"),
    },
    "uk": {
        "site": ("сайт {host}", None),
        "page": ("сторінка {name} на {host}", "сторінка {name}"),
        "webFile": ("сторінка {ext} {name} на {host}", "файл {ext} {name}"),
        "file": ("файл {ext} {name} на {host}", "файл {ext} {name}"),
        "repo": ("репозиторій {repo} користувача {user}", "репозиторій {repo}"),
        "repoFile": ("файл {name} у репозиторії {repo}", "файл {name}"),
        "issue": ("задача в репозиторії {repo}", None),
        "pull": ("пул реквест у репозиторії {repo}", None),
        "profile": ("профіль {user} на {host}", "профіль {user}"),
        "video": ("відео на {host}", None),
        "channel": ("канал {name} на {host}", "канал {name}"),
        "playlist": ("плейлист на {host}", None),
        "thread": ("тема {name} на {host}", "тема {name}"),
        "question": ("питання {name} на {host}", "питання {name}"),
        "article": ("стаття {name} на {host}", "стаття {name}"),
        "package": ("пакет {name} на {host}", "пакет {name}"),
        "post": ("допис користувача {user} на {host}", "допис користувача {user}"),
    },
    "ja": {
        "site": ("サイト {host}", None),
        "page": ("{host}のページ {name}", "ページ {name}"),
        "webFile": ("{host}の{ext}ページ {name}", "{ext}ファイル {name}"),
        "file": ("{host}の{ext}ファイル {name}", "{ext}ファイル {name}"),
        "repo": ("{user}のリポジトリ {repo}", "リポジトリ {repo}"),
        "repoFile": ("リポジトリ {repo}のファイル {name}", "ファイル {name}"),
        "issue": ("リポジトリ {repo}のイシュー", None),
        "pull": ("リポジトリ {repo}のプルリクエスト", None),
        "profile": ("{host}のプロフィール {user}", "プロフィール {user}"),
        "video": ("{host}の動画", None),
        "channel": ("{host}のチャンネル {name}", "チャンネル {name}"),
        "playlist": ("{host}のプレイリスト", None),
        "thread": ("{host}のスレッド {name}", "スレッド {name}"),
        "question": ("{host}の質問 {name}", "質問 {name}"),
        "article": ("{host}の記事 {name}", "記事 {name}"),
        "package": ("{host}のパッケージ {name}", "パッケージ {name}"),
        "post": ("{host}の{user}の投稿", "{user}の投稿"),
    },
    "zh": {
        "site": ("网站 {host}", None),
        "page": ("{host}上的页面 {name}", "页面 {name}"),
        "webFile": ("{host}上的{ext}页面 {name}", "{ext}文件 {name}"),
        "file": ("{host}上的{ext}文件 {name}", "{ext}文件 {name}"),
        "repo": ("{user}的仓库 {repo}", "仓库 {repo}"),
        "repoFile": ("仓库 {repo}中的文件 {name}", "文件 {name}"),
        "issue": ("仓库 {repo}中的问题", None),
        "pull": ("仓库 {repo}中的拉取请求", None),
        "profile": ("{host}上的个人资料 {user}", "个人资料 {user}"),
        "video": ("{host}上的视频", None),
        "channel": ("{host}上的频道 {name}", "频道 {name}"),
        "playlist": ("{host}上的播放列表", None),
        "thread": ("{host}上的帖子 {name}", "帖子 {name}"),
        "question": ("{host}上的问题 {name}", "问题 {name}"),
        "article": ("{host}上的文章 {name}", "文章 {name}"),
        "package": ("{host}上的软件包 {name}", "软件包 {name}"),
        "post": ("{host}上{user}的帖子", "{user}的帖子"),
    },
}

# Nazwy znanych serwisów czytane zamiast domeny.
SITE_NAMES = {
    "youtube.com": "YouTube", "youtu.be": "YouTube", "github.com": "GitHub", "gitlab.com": "GitLab",
    "bitbucket.org": "Bitbucket", "codeberg.org": "Codeberg", "reddit.com": "Reddit", "wikipedia.org": "Wikipedia",
    "stackoverflow.com": "Stack Overflow", "x.com": "X", "twitter.com": "X", "vimeo.com": "Vimeo",
    "npmjs.com": "npm", "pypi.org": "PyPI", "nuget.org": "NuGet",
}
# Serwisy z repozytoriami w adresach /użytkownik/repozytorium.
REPO_HOSTS = {"github.com", "gitlab.com", "bitbucket.org", "codeberg.org"}
# Serwisy pytań i odpowiedzi (adres /questions/numer/tytuł).
QA_HOSTS = {"stackoverflow.com", "superuser.com", "serverfault.com", "askubuntu.com"}
# Rejestry pakietów: domena -> człon adresu przed nazwą pakietu.
PACKAGE_HOSTS = {"npmjs.com": "package", "pypi.org": "project", "crates.io": "crates", "nuget.org": "packages"}
# Człony adresu, po których zwykle stoi tytuł wątku na forum.
THREAD_MARKERS = {"t", "thread", "threads", "topic", "topics", "discussion", "discussions", "viewtopic.php"}
# Rozszerzenia stron internetowych (czytane jako „strona”, nie „plik”).
WEB_EXTENSIONS = {"html", "htm", "shtml", "php", "asp", "aspx", "jsp"}
# Nazwy stron, które nic nie mówią (wtedy liczy się folder wyżej).
GENERIC_PAGES = {"index", "default", "home", "main"}

# Link: adres z http(s):// albo zaczynający się od www.
LINK = re.compile(r"(?:https?://|\bwww\.)[^\s<>()\[\]`]+")
# Znaki kończące zdanie, które przykleiły się do końca linku.
TRAILING_PUNCTUATION = ".,;:!?'\""
# Kody i identyfikatory, których nie czytamy: litery z cyframi (dQw4w9WgXcQ), długie liczby.
CODE_TOKEN = re.compile(r"^(?:(?=.*[0-9])(?=.*[A-Za-z])[A-Za-z0-9]{5,}|[0-9]{5,})$")
# Znacznik linku na czas obróbki ścieżek (żeby ścieżki nie zmieniały adresów).
PLACEHOLDER = "\u0000{}\u0000"
PLACEHOLDER_PATTERN = re.compile("\u0000([0-9]+)\u0000")

# endregion


# region Nazwy


def readableName(segment):
    """Zamienia człon adresu na słowa: bez myślników, podkreśleń i kropek, bez kodów i długich numerów."""
    words = re.split(r"[\s_.+~-]+", unquote(segment))
    return " ".join(w for w in words if w and not CODE_TOKEN.match(w))


def lastReadable(segments):
    """Ostatni człon adresu, który da się sensownie przeczytać (pomija kody, same numery i „index”)."""
    for segment in reversed(segments):
        stem = splitFileName(segment)[0]
        # „index” nic nie mówi, a sam numer (np. wątku czy strony) nie jest nazwą.
        if stem.lower() in GENERIC_PAGES or stem.isdigit():
            continue
        name = readableName(stem)
        if name:
            return name
    return ""


def fileName(segment):
    """Nazwa pliku z repozytorium tak jak przy ścieżkach: „speaker, py”."""
    stem, ext = splitFileName(unquote(segment))
    name = readableName(stem) or stem
    return f"{name}, {ext}" if ext else name


# endregion


# region Rozpoznawanie


def classifyLink(host, segments):
    """Rozpoznaje rodzaj linku i jego części: zwraca (rodzaj, pola do szablonu)."""
    first = segments[0] if segments else ""
    if host in ("youtube.com", "youtu.be"):
        if first.startswith("@") and readableName(first[1:]):
            return "channel", {"name": readableName(first[1:])}
        if first in ("c", "user") and len(segments) > 1 and readableName(segments[1]):
            return "channel", {"name": readableName(segments[1])}
        if first == "playlist":
            return "playlist", {}
        return ("video", {}) if segments else ("site", {})
    if host == "vimeo.com" and segments:
        return "video", {}
    if host in REPO_HOSTS and segments:
        user = readableName(first)
        if len(segments) == 1:
            return ("profile", {"user": user}) if user else ("site", {})
        repo = readableName(segments[1]) or segments[1]
        rest = segments[2:]
        if rest and rest[0] == "-":
            rest = rest[1:]
        if rest and rest[0] == "issues" and len(rest) > 1:
            return "issue", {"repo": repo}
        if rest and rest[0] in ("pull", "pulls", "merge_requests") and len(rest) > 1:
            return "pull", {"repo": repo}
        if rest and rest[0] in ("blob", "tree", "raw", "src") and len(rest) > 2:
            return "repoFile", {"repo": repo, "name": fileName(rest[-1])}
        return "repo", {"repo": repo, "user": user or segments[0]}
    if host == "reddit.com" and "comments" in segments:
        index = segments.index("comments")
        name = lastReadable(segments[index + 2:index + 3])
        if name:
            return "thread", {"name": name}
    if (host in QA_HOSTS or host.endswith(".stackexchange.com")) and first == "questions":
        name = lastReadable(segments[2:3]) or lastReadable(segments[1:2])
        if name:
            return "question", {"name": name}
    if host == "wikipedia.org" and first == "wiki" and len(segments) > 1:
        return "article", {"name": readableName(segments[1])}
    if host in PACKAGE_HOSTS and first == PACKAGE_HOSTS[host] and len(segments) > 1:
        return "package", {"name": readableName(segments[-1] if first == "package" else segments[1])}
    if host in ("x.com", "twitter.com") and segments:
        user = readableName(first)
        if user and "status" in segments:
            return "post", {"user": user}
        if user and len(segments) == 1:
            return "profile", {"user": user}
    for index, segment in enumerate(segments):
        if segment.lower() in THREAD_MARKERS:
            name = lastReadable(segments[index + 1:])
            if name:
                return "thread", {"name": name}
    if not segments:
        return "site", {}
    stem, ext = splitFileName(unquote(segments[-1]))
    if ext and readableName(stem) and stem.lower() not in GENERIC_PAGES:
        kind = "webFile" if ext in WEB_EXTENSIONS else "file"
        return kind, {"name": readableName(stem), "ext": ext.upper()}
    name = lastReadable(segments)
    return ("page", {"name": name}) if name else ("site", {})


def describeLink(link, mode, language):
    """Opis linku w trybie opisowym albo „tylko nazwa”, w języku czytanego tekstu."""
    parts = urlsplit(link if "://" in link else "http://" + link)
    host = (parts.hostname or "").lower()
    for prefix in ("www.", "m.", "mobile."):
        if host.startswith(prefix):
            host = host[len(prefix):]
    if host.endswith(".wikipedia.org"):
        host = "wikipedia.org"
    segments = [s for s in parts.path.split("/") if s]
    kind, fields = classifyLink(host, segments)
    templates = LINK_TEMPLATES.get((language or "en").split("_")[0], LINK_TEMPLATES["en"])
    full, short = templates[kind]
    template = short if mode == "nameOnly" and short else full
    values = {"name": "", "ext": "", "user": "", "repo": "", **fields}
    return template.format(host=SITE_NAMES.get(host, host), **values)


# endregion


# region Linki w tekście


def announceLink(spoken, language):
    """Dodaje zapowiedź klikalnego linku („link do …”) i odmienia pierwsze słowo opisu."""
    code = (language or "en").split("_")[0]
    first, _, rest = spoken.partition(" ")
    first = LINK_PREFIX_FORMS.get(code, {}).get(first, first)
    return f"{LINK_PREFIXES.get(code, LINK_PREFIXES['en'])} {first} {rest}".rstrip()


def spokenLink(raw, mode, language, announce=True):
    """Zwraca link w wybranym trybie (adres albo opis); klikalny link może dostać zapowiedź „link do”."""
    link = raw.rstrip(TRAILING_PUNCTUATION)
    tail = raw[len(link):]
    if mode == "off":
        # Tylko wewnętrznie (np. rozpoznawanie języka): link znika z tekstu.
        return " " + tail
    spoken = describeLink(link, mode, language) if mode in ("descriptive", "nameOnly") else link
    isClickable = link.lower().startswith(("http://", "https://"))
    return (announceLink(spoken, language) if announce and isClickable else spoken) + tail


def markdownLink(match, mode, language, announce=True):
    """Link Markdown [opis](adres): na ekranie widać tylko klikalny opis, więc czytany jest „link do opis”."""
    label = match.group(1).strip()
    if LINK.fullmatch(label):
        # Opis sam jest adresem: zostaje adres, który hideLinks przeczyta jako klikalny.
        return label if label.lower().startswith(("http://", "https://")) else "https://" + label
    if mode == "off" or not announce:
        return label
    return announceLink(label, language)


def hideLinks(text, mode, language, announce=True):
    """Zamienia linki na znaczniki i zwraca (tekst, lista tekstów do wstawienia z powrotem)."""
    spoken = []

    def keep(match):
        spoken.append(spokenLink(match.group(0), mode, language, announce))
        return PLACEHOLDER.format(len(spoken) - 1)

    return LINK.sub(keep, text), spoken


def restoreLinks(text, spoken):
    """Wstawia przeczytane linki w miejsce znaczników."""
    return PLACEHOLDER_PATTERN.sub(lambda m: spoken[int(m.group(1))], text)


# endregion