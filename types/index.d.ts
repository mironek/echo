// Typy danych Echo: stan serwera mowy, katalog głosów, postęp instalacji i wartości w $.state.

export type EchoLanguage = { code: string; name: string }

// Stan serwera mowy (odpowiedź /status) i ustawienia użytkownika.
export type EchoStatus = {
  isOnline: boolean
  apiVersion: number
  pluginVersion: string
  serverRoot: string
  dataDir: string
  canPlayAudio: boolean
  sessionId: string
  isSessionLoaded: boolean
  historyDays: number
  savedAnswers: number
  state: 'idle' | 'speaking' | 'paused'
  visual: EchoVisual | null
  visualizer: string
  visualizerColor: string
  pathReading: string
  linkReading: string
  announceLinks: boolean
  // Dźwięk wyniku na koniec pracy Claude'a (starszy serwer go nie podaje = włączony).
  answerCue?: boolean
  englishPronunciation: boolean
  readingIndicator: string
  // Dyktowanie z klawisza (serwer na Windows): włączenie, kody i nazwy klawisza dyktowania i klawisza wysyłania,
  // który klawisz serwer właśnie przypisuje (czeka na naciśnięcie): 'key', 'send' albo null.
  keyDictationAvailable?: boolean
  keyDictation?: boolean
  dictationKey?: number
  dictationKeyName?: string
  dictationSendKey?: number
  dictationSendKeyName?: string
  // Gdzie działa klawisz dyktowania: 'claude' (tylko w oknie Claude na wierzchu) albo 'global' (wszędzie).
  dictationScope?: string
  // Która rola czeka na klawisz: 'key', 'send', 'prev', 'toggle', 'next', 'stop' albo null.
  capturingKey?: string | null
  // Skróty numpada (serwer na Windows): włączenie i zakres ('claude' albo 'global').
  keyShortcutsAvailable?: boolean
  keyShortcuts?: boolean
  shortcutScope?: string
  // Nazwy klawiszy skrótów według roli (prev, toggle, next, stop); pusty tekst = brak klawisza.
  shortcutKeyNames?: Record<string, string>
  // Klucze bloków Markdownu czytanej sekcji (początki tekstu); null, gdy nic nie jest czytane.
  reading: string[] | null
  // Początki sekcji do listy sekcji na pasku (puste dla niezaładowanej sesji).
  sections: string[]
  index: number
  total: number
  detected: string | null
  voice: string | null
  error: string | null
  language: string
  speed: number
  // Tryb czytania: manual, final, thinking, live.
  readingMode: string
  // Wyciszenie (głośnik na pasku): Echo samo nic nie czyta ani nie gra dźwięku wyniku; ▶ działa.
  muted?: boolean
  soundCues: boolean
  soundPack: string
  soundPacks: { id: string; name: string }[]
  isTurnActive: boolean
  voiceForLanguage: Record<string, string>
  languages: EchoLanguage[]
  voices: string[]
  downloading: string | null
  queued: string[]
  downloadError: string | null
}

// Wizualizacja czytanej sekcji: obwiednia głośności (poziomy 0-1 co `step` sekund) i czas startu sekcji.
export type EchoVisual = {
  id: string
  startedAt: number
  duration: number
  step: number
  levels: number[]
}

// Jeden głos z katalogu Piper.
export type EchoCatalogVoice = {
  voice: string
  name: string
  region: string
  quality: string
  sizeMB: number
  speakers: number
  speakerNames: string[]
  isInstalled: boolean
}

// Język z katalogu Piper i jego głosy.
export type EchoCatalogGroup = {
  code: string
  name: string
  nativeName: string
  voices: EchoCatalogVoice[]
  installedCount: number
}

// Postęp pierwszej instalacji (Python, Piper) i uruchamiania serwera: klucz tekstu i jego parametry.
export type EchoSetup = {
  phase: 'idle' | 'checking' | 'installing' | 'starting' | 'failed'
  message: string
  params: Record<string, string>
}

// Wskaźnik czytania w odpowiedzi: klucze czytanych bloków, rodzaj i zabarwienie tekstu (hex, tryb „Kolor”).
export type EchoReadingMarker = { keys: string[]; mode: 'italic' | 'lines' | 'color' | 'arrow'; tint: string }

declare module 'claude-code' {
  interface PluginState {
    echo: {
      status: Shaped<EchoStatus | null>
      catalog: Shaped<EchoCatalogGroup[]>
      expandedLanguage: string
      expandedModel: string
      isSettingsOpen: boolean
      setup: Shaped<EchoSetup>
      uiLanguage: string
      isActivated: Shaped<boolean | null>
      serverGraceUntil: number
      readingMarker: Shaped<EchoReadingMarker | null>
    }
  }
}
