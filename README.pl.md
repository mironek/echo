<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
  <img src="assets/logo-light.png" alt="Echo" width="128">
</picture>

# Echo

[English](README.md) | **Polski**

Wtyczka do Claude Code (terminal i aplikacja desktopowa Claude, zakładka Code), która **czyta odpowiedzi Claude'a na głos** lokalnymi głosami neuronowymi [Piper](https://github.com/OHF-Voice/piper1-gpl). Mowa powstaje w całości na Twoim komputerze: tekst nie jest nigdzie wysyłany.

Działa na Windows, macOS i Linuksie (przetestowane na Windows; macOS i Linux są obsługiwane, ale jeszcze nie przetestowane).

**Prywatne i lokalne z założenia:**

- **Nic nie wychodzi z Twojego komputera** - bez chmury, bez konta, za darmo. Mowa powstaje lokalnie.
- **Tylko lokalnie** - serwer mowy nasłuchuje na `127.0.0.1`, więc nie da się z nim połączyć z sieci.
- **Bez śledzenia** - bez telemetrii i analityki, Twoje rozmowy nigdzie nie są wysyłane.
- **Wszystko w jednym miejscu** - środowisko Pythona i głosy leżą w folderze danych wtyczki; nic nie jest instalowane w systemie.
- **Nie rusza odpowiedzi Claude'a** - tylko czyta je na głos (szczegóły: „Co Echo zmienia w Claude Code” niżej).

## Instalacja

**Wymagania:** Python 3.9 lub nowszy ([python.org](https://www.python.org/downloads/)). Na Linuksie dodatkowo odtwarzacz dźwięku: `paplay` (PulseAudio/PipeWire), `pw-play`, `aplay` albo `ffplay`.

W Claude Code (terminal lub VS Code) wpisz w polu wiadomości dwie komendy - działają w każdej wersji:

```
/plugin marketplace add mironek/echo
```

```
/plugin install echo@echo
```

`echo@echo` znaczy: wtyczka `echo` z marketplace o nazwie `echo`. Nowsze wersje Claude Code przyjmują też jedną komendę: `/plugin install echo --marketplace mironek/echo`.

Z wiersza poleceń:

```
claude plugin marketplace add mironek/echo
claude plugin install echo@echo
```

W aplikacji desktopowej: **+** obok pola wiadomości → **Plugins** → **Add marketplace**, wpisz `mironek/echo`, potem **Add plugin** przy Echo. Wtyczka zainstalowana w aplikacji desktopowej działa też w VS Code (te same ustawienia Claude Code).

**Zaraz po instalacji:** jeśli pasek Echo nie pojawi się sam, wpisz w polu wiadomości `/reload-plugins` (albo otwórz nowy czat) - dopiero wtedy Claude Code wczytuje nowe wtyczki.

### Aktualizacja

Claude Code nie aktualizuje sam wtyczek z marketplace'ów spoza Anthropic - automatyczna aktualizacja jest domyślnie wyłączona i tylko Ty możesz ją włączyć. Sposoby na nową wersję Echo:

- **Z Echo:** przycisk **Sprawdź aktualizacje** w ustawieniach Echo (⚙, grupa *Ogólne*) albo `/echo aktualizuj`. Echo odświeża swój marketplace i aktualizuje się poleceniem `claude`, a potem prosi o wpisanie `/reload-plugins`.
- **Automatycznie:** wpisz `/plugin`, otwórz zakładkę **Marketplaces**, wybierz `echo` i włącz auto-update. Claude Code będzie wtedy sprawdzać nowe wersje w tle.
- **Z wiersza poleceń:**

```
claude plugin marketplace update echo
claude plugin update echo@echo
```

Jeśli przycisk **Update** na liście wtyczek jest nieaktywny, marketplace nie został jeszcze odświeżony - Claude Code widzi wciąż starą wersję. Najpierw odśwież marketplace (którymkolwiek sposobem wyżej).

### Co Echo zmienia w Claude Code

Przy instalacji wtyczki Claude Code ostrzega, że wtyczki mogą zmieniać jego działanie - dlatego wyjaśniamy dokładnie, co robi Echo. Echo tylko czyta widoczne odpowiedzi Claude'a, żeby wypowiedzieć je na Twoim komputerze, i przekazuje każdą odpowiedź dalej bez zmian; jedyne, co dodaje, to jedno zdanie w instrukcjach Claude'a z prośbą, żeby wiadomości dla Ciebie pisał zwykłym, widocznym tekstem - wtedy da się je przeczytać na głos.

- **Czyta:** wysłane przez Ciebie pytania (tylko po to, żeby wiedzieć, kiedy zaczyna się nowa odpowiedź), odpowiedzi Claude'a i ich strumień na żywo (przekazywany dalej bez zmian: nic nie jest dodawane, usuwane ani przerabiane).
- **Zmienia:** jedno dodane zdanie w instrukcjach systemowych Claude'a - nic więcej w Twoich pytaniach, odpowiedziach Claude'a, narzędziach ani plikach.
- **Uruchamia:** lokalny serwer mowy (Python), który nasłuchuje tylko na `127.0.0.1`; przy pierwszym uruchomieniu instaluje Piper z PyPI i pobiera głosy z Hugging Face.
- **Nigdy:** nie zbiera telemetrii, nie śledzi Cię i nigdzie nie wysyła Twoich rozmów.

### Pierwsze uruchomienie

Echo samo przygotowuje wszystko w folderze danych wtyczki; na pasku widać postęp:

1. szuka Pythona i tworzy dla siebie osobne środowisko (venv),
2. instaluje Piper (`pip install piper-tts`): to trwa kilka minut, tylko za pierwszym razem,
3. uruchamia lokalny serwer mowy,
4. pobiera podstawowy pakiet głosów: angielski (Ryan) i polski (MC Speech), po ok. 60 MB każdy. Kolejne głosy dodasz jednym kliknięciem w panelu języków,
5. pokazuje **Echo gotowe** z przyciskiem **Uruchom Echo** - Echo zaczyna czytać dopiero po jego kliknięciu (jednorazowo; kolejne sesje startują same).

O każdym etapie informują powiadomienia. Dopóki nie klikniesz **Uruchom Echo**, Echo nic nie czyta i niczego nie zmienia w Claude Code.

Od razu po instalacji: interfejs po angielsku, tryb **Wszystko**, Głos **Auto**, dźwięki **Delikatny**, pamięć **30 dni** - wszystko to ustala plik `startup.json` (niżej).

Jeśli czegoś brakuje (np. Pythona), pasek pokaże komunikat i przycisk **Uruchom**, żeby spróbować ponownie.

### Ustawienia startowe (`startup.json`)

Plik `startup.json` w folderze wtyczki ustala, jak Echo działa zaraz po instalacji - bez żadnej konfiguracji. Zmiana pliku działa dla ustawień, których użytkownik jeszcze nie zmienił (czyli przy nowej instalacji); swoje wybory użytkownik zmienia w ⚙. Klucze zaczynające się od `_` to komentarze.

| Klucz | Domyślnie | Znaczenie |
|---|---|---|
| `uiLanguage` | `"en"` | Język interfejsu Echo: `en`, `pl`, `de`, `fr`, `it`, `es`, `pt`, `ru`, `uk`, `ja`, `zh` |
| `readingMode` | `"live"` | Tryb autoczytania: `manual` (Ręcznie), `thinking` (Myślenie), `final` (Wynik; dawne `auto` też działa), `live` (Wszystko) |
| `answerCue` | `true` | Dźwięk **wyniku** na koniec pracy Claude'a (`true`/`false`; `false` = tylko dźwięki startu i końca) |
| `voice` | `"auto"` | Głos: `auto` (rozpoznaje język odpowiedzi) albo kod języka, np. `pl` |
| `fallbackLanguage` | `"system"` | Język, gdy Auto nie rozpozna tekstu: `system` (język systemu, jeśli ma zainstalowany głos) albo kod języka |
| `speed` | `1.0` | Tempo czytania, 0.8-2.0 |
| `sounds` | `"soft"` | Dźwięki: `off`, `soft` (Delikatny), `bell` (Dzwonek), `drop` (Kropla) |
| `memoryDays` | `30` | Pamięć odpowiedzi czatu w dniach: `0` (wyłączona), `7`, `30`, `90` |
| `visualizer` | `"wave"` | Wizualizacja czytania: `off`, `wave` (Fala), `bars` (Słupki), `dot` (Kropka) |
| `pathReading` | `"descriptive"` | Czytanie ścieżek plików: `literal` (dosłownie), `descriptive` (opisowo: dysk, foldery, nazwa pliku, bez `\`, `_` i `-`) albo `nameOnly` (tylko nazwa pliku) |
| `linkReading` | `"descriptive"` | Czytanie linków: `literal` (adres dosłownie), `descriptive` (co to jest i gdzie, np. "repozytorium echo użytkownika mironek", "wideo na YouTube") albo `nameOnly` (samo co to jest, np. "repozytorium echo"); w dwóch ostatnich kody i identyfikatory nie są czytane. Klikalne linki (http/https, linki Markdown) zaczynają się od "link do", gdy włączone jest `announceLinks`; zwykły tekst typu `www.example.com` nigdy |
| `announceLinks` | `true` | Zapowiedź "link do" przed klikalnymi linkami (`true`/`false`) |
| `readingIndicator` | `"arrow"` | Wskaźnik czytanej sekcji w odpowiedzi: `off` (wyłączony), `italic` (kursywa), `lines` (linia nad i pod sekcją) albo `arrow` ("▶" na początku sekcji) |
| `keyDictation` | `true` | Dyktowanie z klawisza w aplikacji Claude (Windows) |
| `dictationKey` | `106` | Kod tego klawisza (kod wirtualnego klawisza Windows; `106` = Num *, `163` = prawy Ctrl; kody jak w `shortcutPrevKey`) |
| `dictationSendKey` | `109` | Klawisz trzymany przy puszczeniu klawisza dyktowania, żeby wysłać wiadomość (`109` = Num -, `161` = prawy Shift, `16` = dowolny Shift) |
| `dictationScope` | `"claude"` | Gdzie działa klawisz dyktowania: `claude` (tylko gdy aplikacja Claude jest na wierzchu) albo `global` (w każdym programie; okno Claude musi być na ekranie, może być zasłonięte, ale nie zminimalizowane) |
| `keyShortcuts` | `true` | Skróty klawiszowe czytania (Windows): poprzednia sekcja, odtwórz/pauza, następna sekcja, stop (gdy nic nie gra: odtwórz od początku) |
| `shortcutPrevKey`, `shortcutToggleKey`, `shortcutNextKey`, `shortcutStopKey`, `shortcutMuteKey` | `549`, `524`, `551`, `557`, `558` | Klawisze skrótów: kod wirtualnego klawisza Windows, plus `512` dla samego klawisza numpada albo `256` dla samego osobnego klawisza (np. Delete i Num Del mają ten sam kod); `0` = brak klawisza. Domyślnie Num 4, Num 5, Num 6, Num 0, Num Del przy wyłączonym NumLocku |
| `shortcutScope` | `"claude"` | Gdzie działają skróty: `claude` (tylko gdy aplikacja Claude jest na wierzchu) albo `global` (w każdym programie) |
| `englishPronunciation` | `true` | Angielskie słowa (kod, nazwy plików, opisy linków, angielskie zdania, częste angielskie słowa) czytane polskim głosem z angielską wymową (`true`/`false`; na razie tylko po polsku) |
| `visualizerColor` | `"orange"` | Kolor wizualizacji: `orange`, `white`, `blue`, `teal`, `green`, `lime`, `purple`, `pink`, `red`, `yellow` albo własny `#hex` |
| `defaultVoices` | Ryan, MC Speech | Głosy pobierane przy pierwszym uruchomieniu (klucze z katalogu Piper) |

**Jak Echo wybiera głos bez ustawień:** w trybie Auto rozpoznaje język odpowiedzi spośród języków, które mają zainstalowany głos (polski tekst - polski głos, angielski - angielski). Gdy nie da się go rozpoznać, bierze `fallbackLanguage`, a gdy ten nie ma głosu - pierwszy zainstalowany język. W obrębie języka czyta głosem wybranym w ⚙, a bez wyboru - pierwszym zainstalowanym (dla polskiego MC Speech, dla angielskiego Ryan). Wiadomości, które przyjdą, zanim pobiorą się głosy, czekają i zostaną przeczytane, gdy tylko pierwszy głos będzie gotowy.

### Instalacja z npm

Pakiet `claude-echo-tts` zawiera tę samą wtyczkę. Marketplace może wskazywać na niego zamiast na repozytorium:

```json
{
  "name": "echo-npm",
  "owner": { "name": "<autor>" },
  "plugins": [{ "name": "echo", "source": { "source": "npm", "package": "claude-echo-tts" } }]
}
```

## Pasek Echo

Pasek nad polem wiadomości:

| Element | Działanie |
|---|---|
| Lista sekcji (np. 3/12 i początek sekcji, tuż za ❮ ▶ ❯) | Wybór sekcji: w trakcie czytania Echo od razu ją czyta, inaczej tylko ją wybiera (▶ zacznie od niej) |
| Tryb autoczytania (za listą sekcji) | Ta sama lista co w ⚙ → *Tryb autoczytania*: zmiana trybu na bieżąco (Ręcznie / Myślenie / Wynik / Wszystko) |
| 🔊 / 🔇 (za trybem autoczytania) | Wyciszenie: 🔊 - Echo działa jak zwykle; po kliknięciu 🔇 - Echo samo milczy: nic nie czyta automatycznie i nie gra dźwięku wyniku, niezależnie od trybu autoczytania (tryb się nie zmienia). Wyciszenie w trakcie czytania od razu robi pauzę. ▶ dalej czyta |
| ❮ i ❯ | Poprzednia i następna sekcja; w trakcie czytania od razu ją czytają. W trakcie czytania zatrzymują się na pierwszej i ostatniej sekcji; gdy czytanie jest zatrzymane, zawijają się (z pierwszej ❮ idzie na ostatnią, z ostatniej ❯ na pierwszą) |
| ▶ / ⏸ | Czyta bieżącą sekcję od jej początku / pauzuje ją |
| ⏹ | Zatrzymuje czytanie i wraca do pierwszej sekcji (wyszarzony, gdy nic nie jest czytane) |
| Skróty klawiszowe (Windows) | Po włączeniu ⚙ → *Klawisze nawigacji* ❮, ▶/⏸, ❯ i ⏹ mają też klawisze; klawisz stopu wciśnięty ponownie włącza czytanie, a klawisz wyciszenia przełącza 🔊/🔇. Domyślnie numpad przy wyłączonym NumLocku (Num 4, Num 5, Num 6, Num 0, układ jak przyciski, i Num Del do wyciszenia); gdy numpad wpisuje cyfry, działa normalnie. *Zmień* przypisuje inny klawisz; klawisz, który ma już inną rolę w Echo (dyktowanie, wysyłanie, inny skrót), jest jej zabierany i tamta rola zostaje bez klawisza. *Klawisze aktywne* decyduje, czy działają tylko w Claude, czy wszędzie |
| Status (po prawej, przed ⚙) | W trakcie czytania animowana wizualizacja mowy (Fala, Słupki albo Kropka - wybór w ⚙ → Wizualizacja); poza czytaniem szary tekst: pauza, gotowy, instalacja głosu |
| ⚙ | Otwiera/zamyka panel **Ustawienia Echo** obok czatu (z własnym przewijaniem, pasek zostaje na miejscu): w grupach - **Ogólne**: Interfejs, Wersja i Sprawdź aktualizacje; **Czytanie**: Głos, + Dodaj głos, Lektor, Tempo, Tryb autoczytania (Ręcznie / Myślenie / Wynik / Wszystko, opis w „Kiedy Echo czyta” poniżej), Dźwięk wyniku, Wskaźnik czytania, Wymowa angielska, Czytanie ścieżek, Czytanie linków, Rozpoznawaj hiperlink, Pamięć i Wyczyść wszystko; **Dyktowanie** (Windows); **Nawigacja** (Windows): Klawisze nawigacji, Poprzednia sekcja, Odtwórz/pauza, Następna sekcja, Start/stop, Wyciszenie, Klawisze aktywne; **Dodatki**: Dźwięki, Wizualizacja, Kolor |
| Głos | **Auto** (rozpoznaje język odpowiedzi) albo konkretny język i głos, np. „Polski: Bass”; zmiana działa od razu |
| Lektor | Pojawia się pod listą Głos, gdy wybrany model ma kilku lektorów (np. Semaine: Obadiah, Poppy…) |
| + Dodaj głos (pod Głos) | Przechodzi do panelu języków (panel ustawień się zamyka; wrócisz do niego przez ⚙) |
| Tempo (np. 1.0×) | Szybkość czytania, 0.8× - 2.0×; zmiana działa od razu, w trakcie czytania |
| Interfejs | Język paska, ustawień i komunikatów Echo |
| ? | Otwiera tę pomoc |

### Jak Echo zbiera tekst

Każde Twoje pytanie zaczyna od nowa: Echo przerywa czytanie, czyści poprzednią odpowiedź (licznik pokazuje 0/0, przyciski są nieaktywne) i czeka na wiadomości od Claude'a. Wiadomości, które trafiają do Claude'a w trakcie jego pracy (powiadomienia, przypomnienia systemowe, pytania dopisane do kolejki), nie czyszczą bieżącej odpowiedzi. Każda kolejna wiadomość Claude'a jest dzielona na **sekcje** i dopisywana na koniec kolejki do przeczytania; licznik rośnie na bieżąco.

Sekcja to jeden akapit, nagłówek, punkt listy (także zagnieżdżony) albo wiersz tabeli - każdy osobno, nawet bardzo krótki, więc łatwo przeskoczyć do wybranej linijki. Akapity dłuższe niż około cztery linie dzielą się między zdaniami na części o podobnej długości. Bloki kodu, adresy linków i formatowanie są pomijane. Wiadomości subagentów nie są czytane.

### Kiedy Echo czyta

| Tryb | Co się dzieje |
|---|---|
| **Wszystko** | Każda wiadomość Claude'a jest czytana od razu, gdy się pojawi. Jeśli w trakcie czytania przyjdzie następna, Echo przeczyta ją po skończeniu bieżącej - po kolei, bez pomijania. Kolejne wiadomości oddziela cichy sygnał |
| **Wynik** | W trakcie pracy Claude'a nic nie jest czytane samo, ale sekcje się zbierają i możesz je puścić przyciskiem ▶. Gdy Claude skończy, Echo zaczyna czytać od **pierwszej sekcji ostatniej odpowiedzi** - tekstu napisanego po ostatnim użyciu narzędzia, czyli podsumowania z wynikami (bez narzędzi: od sekcji 1). Wcześniejsze sekcje zostają: wrócisz do nich przyciskiem ❮. Przerwana odpowiedź (np. gdy zatrzymasz Claude'a) nie jest czytana sama |
| **Myślenie** | Echo czyta tylko to, co Claude pisze **w trakcie pracy**: wiadomość jest czytana, gdy po niej przyjdzie użycie narzędzia, więc wiadomo, że to nie jest ostateczna odpowiedź. Gdy Claude skończy, odpowiedzi nie czyta: gra dźwięk **wyniku** (po dokończeniu czytanej wiadomości), a ▶ czeka na pierwszej sekcji odpowiedzi |
| **Ręcznie** | Echo nic nie czyta samo. ▶ czyta od bieżącej sekcji do końca kolejki - w każdej chwili, gdy są sekcje, także w trakcie pracy Claude'a. Gdy Claude skończy, gra dźwięk **wyniku**, a ▶ czeka na pierwszej sekcji ostatniej odpowiedzi |

Gdy w aplikacji Claude wyjdziesz z czatu, który Echo czyta - do innego czatu, ustawień, Plugins, wyszukiwania - Echo **robi pauzę** (z dźwiękiem końca); ▶ w tym czacie wznawia. Minimalizacja aplikacji albo przejście do innego programu nie zatrzymuje czytania: Echo czyta dalej w tle.

Po pauzie (⏸) nowe wiadomości tylko dopisują się do kolejki; czytanie wznowisz przyciskiem ▶. Ostatnia odpowiedź zostaje zapamiętana osobno dla każdego czatu (zob. „Pamięć odpowiedzi” niżej).

### Dyktowanie (Windows)

Gdy dyktujesz w aplikacji Claude (przycisk mikrofonu), Echo **od razu wstrzymuje czytanie**, bez dźwięku końca - inaczej dyktowanie złapałoby głos Echo. Bieżąca sekcja zostaje, więc ▶ ją wznowi.

**Dyktowanie z klawisza** (⚙ → **Dyktowanie**: *Dyktowanie z klawisza*, *Przytrzymaj klawisz*, *Wyślij z klawiszem*, *Klawisze aktywne*; domyślnie wyłączone): przytrzymaj klawisz (domyślnie **prawy Ctrl**), żeby dyktować, puść, żeby skończyć - tekst zostaje w polu wiadomości. **Nagraj i wyślij**: trzymaj klawisz wysyłania (domyślnie **prawy Shift**) w chwili puszczenia klawisza dyktowania - Echo czeka na tekst z dyktowania i wysyła wiadomość. Klawisz wysyłania możesz w trakcie dyktowania wcisnąć i puścić (rozmyślić się); liczy się jego stan przy puszczeniu, a puszczenie obu klawiszy naraz (klawisz wysyłania do 0,4 s wcześniej) też wysyła. Wysyłane jest to, co jest w polu wiadomości, także gdy nic nowego nie zostało podyktowane; pusta wiadomość nie jest wysyłana.

- Klawisz włącza dyktowanie tylko wtedy, gdy aplikacja Claude jest na wierzchu i otwarty jest czat z polem wiadomości (nie w Plugins, ustawieniach ani wyszukiwaniu). W trakcie nagrywania możesz przejść do innych okien - liczy się tylko puszczenie klawisza.
- **Klawisze aktywne** → *Globalnie*: klawisz działa w każdym programie (przeglądarka, edytor). Echo nagrywa w oknie Claude w tle, a program, w którym jesteś, nie traci fokusu. Okno Claude musi być na ekranie z otwartym czatem - może być zasłonięte innymi oknami, ale nie zminimalizowane.
- Klawisz dyktowania, który wpisuje znak (np. `/` albo `~`), nadal go wpisuje: krótkie stuknięcie oddaje znak, tak samo szybkie pisanie (`/e` bez puszczenia `/`); dyktowanie włącza tylko przytrzymanie.
- Krótkie stuknięcie nigdy nic nie nagrywa. Inny klawisz (poza klawiszem wysyłania) naciśnięty przed startem nagrywania albo w jego pierwszej sekundzie (np. Ctrl+C) oznacza zwykły skrót: nic nie zostaje nagrane ani wysłane.
- **Zmień** przypisuje klawisz (dyktowania albo wysyłania): naciśnij go (Esc anuluje). Nie można użyć liter, cyfr, Enter, Spacji, Esc, Tab ani klawiszy Windows.
- Echo wciska za Ciebie przycisk „Press and hold to record” aplikacji (bez ruszania kursora), więc tekst z dyktowania widzisz tak samo jak przy przycisku.

### Dźwięki

Dźwięki oznaczają **początek i koniec czytania**, a nie każdą sekcję:

- **początek** (rosnące tony) - Echo zaczyna czytać po ciszy,
- **koniec** (opadające tony) - kolejka się skończyła albo czytanie przerwała pauza lub stop,
- **między wiadomościami** (jeden, cichszy ton) - tylko w trybie Wszystko, gdy Echo przechodzi do następnej wiadomości Claude'a,
- **wynik** (trzy rosnące tony) - Claude skończył pracę: w trybach Wszystko i Wynik gra zamiast dźwięku początku (albo między wiadomościami) tuż przed ostatnią odpowiedzią; w trybach Ręcznie i Myślenie gra sam (po dokończeniu czytania), a ▶ czeka na odpowiedzi. Nie gra przy przechodzeniu między sekcjami ani gdy Claude został przerwany. Wyłączysz go w ⚙ → **Dźwięk wyniku**: wtedy ostatnia odpowiedź zaczyna się zwykłym dźwiękiem początku, a czytanie kończy dźwiękiem końca.

W ⚙ na liście **Dźwięki** wybierzesz zestaw: **Delikatny** (domyślny), **Dzwonek** lub **Kropla** - po wyborze usłyszysz próbkę - albo **Wyłącz**, żeby czytać bez dźwięków. Pliki `sounds/<zestaw>/start.wav`, `end.wav`, `between.wav` i `answer.wav` leżą w folderze danych wtyczki; serwer tworzy brakujące sam, a możesz je podmienić na własne.

### Wizualizacja

W trakcie czytania, w miejscu tekstu stanu, pokazuje się mała animacja w kolorze logo, która reaguje na **prawdziwą głośność czytanej mowy** - pauzy, akcenty, końce zdań. W ⚙ → **Wizualizacja**: **Fala** (domyślnie; płynnie wygasa przy brzegach), **Słupki**, **Kropka** (najbardziej dyskretna) albo **Wyłączona**, a obok **Kolor**: pomarańczowy z logo (domyślnie), biały, niebieski, morski, zielony, limonkowy, fioletowy, różowy, czerwony lub żółty.

Siłę amplitudy każdego efektu (jak bardzo reaguje na głośność) ustawisz w `hooks/config.ts`: `VISUAL_GAIN = { wave: 1.0, bars: 1.0, dot: 1.0 }` - powyżej 1 wzmacnia, poniżej 1 łagodzi. Rozmiar: `VISUAL_SIZE = { wave: 80, bars: 80, dot: 10 }` (fala i słupki - szerokość w pikselach, kropka - największa średnica). Szybkość animacji: `VISUAL_FPS = { wave: 20, bars: 30, dot: 20 }` (klatki na sekundę, najwyżej 30 - tyle razy na sekundę serwer mierzy głośność), a `VISUAL_BAR_JITTER` to drobne drgania słupków, dzięki którym ruszają się także przy głośnej mowie. Tam też jest lista kolorów (`VISUAL_COLORS`).

Prawie nic nie kosztuje: serwer liczy obwiednię głośności sekcji raz (ok. 20 ms), a mod wysyła jeden obrazek SVG na sekcję. Animację odtwarza sama aplikacja, płynnie, bez przerysowywania paska klatka po klatce. W terminalu (bez grafiki) zamiast animacji jest tekst „czyta · język”.

### Pamięć odpowiedzi

Echo pamięta **ostatnią odpowiedź osobno dla każdego czatu** (wątku w historii Claude Code - w aplikacji, terminalu i VS Code). Gdy wrócisz do czatu, ▶ odtworzy jego ostatnią odpowiedź, a nie odpowiedź z innego czatu. Na czat przypada tylko jedna odpowiedź: nowe pytanie zastępuje poprzednią.

Zapisywany jest wyłącznie **tekst** odpowiedzi (mały plik JSON na czat, w folderze `history/` danych wtyczki), nie dźwięk: sekcje są zamieniane na mowę na bieżąco, do plików tymczasowych usuwanych zaraz po przeczytaniu.

W ⚙ → **Pamięć**:

- **7 / 30 / 90 dni** - jak długo trzymać odpowiedź czatu od jego ostatniej zmiany (domyślnie 30 dni). Starsze są usuwane automatycznie: przy starcie serwera i raz na dobę. Wrócisz do projektu po 10-15 dniach - odsłuchasz, o czym była mowa; po terminie odpowiedź znika.
- **Wyłączona** - nic nie trafia na dysk, a zapisane już odpowiedzi są od razu usuwane. Echo pamięta odpowiedzi tylko do zamknięcia serwera mowy; po ponownym uruchomieniu każdy czat zaczyna od zera.
- **Wyczyść wszystko** - natychmiast usuwa zapamiętane odpowiedzi wszystkich czatów (z dysku i z pamięci) i zatrzymuje czytanie.

Echo służy do słuchania na bieżąco, nie do archiwizowania rozmów - dlatego trzyma tylko ostatnią odpowiedź i sprząta po sobie.

Gdy jeden czat czyta, a w innym Claude właśnie odpowiada, odpowiedź drugiego czatu jest tylko zapisywana (nie przerywa czytania); posłuchasz jej przyciskiem ▶ w tamtym czacie. Naciśnięcie ▶, ❮ ❯ lub ⏹ w czacie przełącza Echo na ten czat.

### Język i głos

W ⚙ lista **Głos** ustala, w jakim języku i jakim głosem Echo czyta:

- **Auto** - Echo rozpoznaje język każdej odpowiedzi i czyta ją głosem dla tego języka,
- **konkretny język i głos** (np. „Polski: Bass”) - wszystko jest czytane tym głosem, także tekst w innym języku.

Zmiana działa od razu, także w trakcie czytania.

**Domyślny głos dla Auto:** głos wybrany dla języka zostaje zapamiętany. Wybierz np. „Angielski: Ryan”, a potem wróć na „Auto” - od tej chwili Auto czyta angielskie odpowiedzi Ryanem (i tak osobno dla każdego języka). Bez takiego wyboru Auto używa pierwszego zainstalowanego głosu języka. Na listach Głos i Lektor domyślny głos języka (i lektor) jest oznaczony kropką ◉.

**Język bez głosu:** gdy odpowiedź jest w piśmie, którego żaden zainstalowany głos nie przeczyta (japoński, chiński, koreański, cyrylica, grecki, arabski, hebrajski, hindi, tajski, gruziński), Echo nie czyta jej obcym głosem - pasek pokazuje „brak głosu: <język>”. Po zainstalowaniu głosu w panelu **+** odpowiedź przeczyta się od razu. Pojedyncze obce słowo w zdaniu nie zmienia języka całego tekstu. Przycisk **+** obok listy otwiera panel języków, w którym dodasz nowy język lub głos.

Lista **Interfejs** zmienia język samego Echo (pasek, ustawienia, panele, komunikaty, słowa komendy `/echo`): angielski (domyślny), polski, niemiecki, francuski, włoski, hiszpański, portugalski, rosyjski, ukraiński, japoński i chiński. Wybór zostaje zapamiętany na kolejne sesje.

Język odpowiedzi Claude'a ustawiasz w samym Claude Code (`"language"` w `settings.json`); Echo tylko czyta to, co Claude napisze.

### Co Echo dopisuje do instrukcji Claude'a

Echo czyta tylko widoczny tekst odpowiedzi (biały), nigdy myślenia Claude'a (szare, zwijane). Żeby nic, co jest do Ciebie, nie trafiło do myślenia, Echo dopisuje do instrukcji systemowych Claude'a jedno krótkie zdanie: wszystko, co jest dla użytkownika - także krótkie komunikaty między krokami - ma być zwykłym tekstem. Nic więcej nie zmienia w zachowaniu Claude'a.

Gdy mimo to wiadomość trafi do myślenia, aplikacja i tak pokazuje ją w czacie. Echo rozpoznaje taki fragment: prawdziwe myślenie dociera do wtyczek puste (zaszyfrowane), a fragment widoczny w czacie ma treść. Echo czyta więc bloki myślenia z treścią (bez bloków kodu, do 1500 znaków) jak zwykłe wiadomości; w `reading.log` są oznaczone jako `thinking (live, read)`.

## Panel języków

Lista wszystkich języków z katalogu Piper: zainstalowane na górze, potem alfabetycznie. Po prawej stronie wiersza języka widać, ile ma głosów (i ile z nich jest zainstalowanych, np. „2/5 głosów”).

- **▸** - rozwija listę głosów języka: nazwa, region, jakość, rozmiar, liczba lektorów,
- **◉ / ○** (na początku wiersza pobranego głosu, w linii ze strzałką języka; niepobrane głosy mają w tym miejscu odstęp) - ◉ oznacza domyślny głos języka, którego używa Auto; kliknięcie ○ ustawia ten głos jako domyślny. Przy modelu z wieloma lektorami kropkę ma każdy lektor; kropka przy samym modelu wybiera zapamiętanego lektora albo pierwszego od góry,
- **Pobierz ⤓** (przy głosie, po prawej) - pobiera ten głos,
- **Usuń ✕** - usuwa zainstalowany głos,
- **Pobieram …** - głos się pobiera (kilka pobiera się po kolei),
- **▸ przy głosie** - model z wieloma lektorami (np. Semaine: Obadiah, Poppy, Prudence, Spike) rozwija listę ich imion. Pobiera się i usuwa cały model naraz, bo wszyscy lektorzy są w jednym pliku.

Głosy pobiera się pojedynczo, nie cały język naraz.

Tryb Auto rozpoznaje: polski, angielski, niemiecki, francuski, włoski, hiszpański, portugalski, czeski, niderlandzki, szwedzki, rosyjski, ukraiński, chiński i japoński. Inne języki wybierz ręcznie.

## Komendy Echo

Wpisz w polu wiadomości. Słowa działają po angielsku i w języku interfejsu (poniżej po polsku; po angielsku: `pause`, `resume`, `next`, `prev`, `stop`, `replay`, `languages`, `restart`, `help`):

| Komenda | Działanie |
|---|---|
| `/echo` | Otwiera panel języków |
| `/echo pauza` | Pauza |
| `/echo wznow` | Czytanie bieżącej sekcji od początku |
| `/echo dalej` | Następna sekcja |
| `/echo wstecz` | Poprzednia sekcja |
| `/echo stop` | Stop |
| `/echo powtorz` | Powtórzenie ostatniej odpowiedzi |
| `/echo restart` | Restart serwera mowy (gdy coś się zawiesi) |
| `/echo aktualizuj` | Odświeża marketplace i aktualizuje Echo do najnowszej wersji |
| `/echo pomoc` | Ta pomoc |

## Pliki

| Miejsce | Zawartość |
|---|---|
| folder wtyczki: `hooks/` | Mod: pasek, panele, komendy (TypeScript) |
| folder wtyczki: `server/` | Lokalny serwer mowy (Python, 127.0.0.1:59125) |
| folder danych wtyczki: `venv/` | Python z Piperem |
| folder danych wtyczki: `voices/` | Pobrane głosy |
| folder danych wtyczki: `config.json` | Ustawienia: język, tempo, wybrane głosy |
| folder danych wtyczki: `server.log` | Log serwera (błędy) |
| folder danych wtyczki: `history/` | Zapamiętana ostatnia odpowiedź każdego czatu (tekst, jeden plik na czat), usuwana po terminie z ⚙ → Pamięć |
| folder danych wtyczki: `reading.log` | Log czytania: nowe pytanie (reset), każda wiadomość Claude'a i co z nią zrobiono, czytane sekcje, pauzy, zmiany ustawień |

Folder danych wtyczki zakłada Claude Code (`CLAUDE_PLUGIN_DATA`); zostaje przy aktualizacji wtyczki.

## Prywatność

- Serwer mowy nasłuchuje tylko lokalnie (`127.0.0.1`), niedostępny z sieci. Odrzuca też zapytania wysyłane przez strony w przeglądarce.
- Internet jest używany wyłącznie przy instalacji: Piper z PyPI (pierwsze uruchomienie) oraz katalog i głosy z Hugging Face (`rhasspy/piper-voices`).
- Japońskie głosy przy instalacji doinstalowują moduł wymowy (`pyopenjtalk-plus` z PyPI).

## Rozwój

Struktura kodu:

- `hooks/` - mod (TypeScript): `register.tsx` podpina zdarzenia, `ui/` to komponenty paska i paneli, `locales/` tłumaczenia (każdy nowy tekst we wszystkich językach), `config.ts` ustawienia, `styles.ts` wspólny wygląd, `visualizer.ts` wizualizacja SVG.
- `server/` - serwer mowy (Python, Piper): `main.py` i pakiet `echo_tts/`.
- `startup.json` - ustawienia nowej instalacji.

Wymowa angielska działa na razie tylko z polskimi głosami. Chcesz ją w swoim języku? [docs/english-pronunciation.md](docs/english-pronunciation.md) opisuje (po angielsku), jak działa i jak dodać język - krok po kroku, także dla agenta AI.

Mod w trakcie pracy ładuje się z folderu przez `CLAUDE_CODE_PLUGIN_DIRS` (i `CLAUDE_CODE_PLUGIN_DIR_WATCH=1` - zmiany wczytują się same).

```
npm install
npm run check
```

## Licencja

Kod Echo: MIT. Echo nie zawiera Pipera: [piper-tts](https://github.com/OHF-Voice/piper1-gpl) (GPL-3.0) instaluje się osobno z PyPI przy pierwszym uruchomieniu. Głosy mają własne licencje - sprawdź kartę głosu na Hugging Face przed użyciem komercyjnym.
