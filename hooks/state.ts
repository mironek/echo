// Stan moda w $.state: wartości, z których rysuje się pasek i panele (przetrwają przeładowanie moda).
// Odczyt i zapis są tylko tutaj: walidator wymaga, żeby read/update stały w pliku, który definiuje atom.

import { atom, read, update } from 'claude-code'
import type { EngineInterface } from 'claude-code'

import type { EchoCatalogGroup, EchoReadingMarker, EchoSetup, EchoStatus } from '../types'
import { DEFAULT_UI_LANGUAGE, useUiLanguage } from './i18n'

// Klucz w $.store (trwa między sesjami), pod którym leży wybrany język interfejsu.
const UI_LANGUAGE_STORE_KEY = 'uiLanguage'

// Ostatni stan serwera mowy; null, gdy serwer nie odpowiada.
const status = atom({ plugin: 'echo', key: 'status' } as const, null, { shape: 'status-19' })
// Katalog języków i głosów do panelu języków.
const catalog = atom({ plugin: 'echo', key: 'catalog' } as const, [], { shape: 'catalog-3' })
// Kod języka rozwiniętego w panelu języków ('' = żaden).
const expandedLanguage = atom({ plugin: 'echo', key: 'expandedLanguage' } as const, '')
// Model z wieloma lektorami rozwinięty w panelu języków ('' = żaden).
const expandedModel = atom({ plugin: 'echo', key: 'expandedModel' } as const, '')
// Czy panel ustawień (⚙) jest otwarty.
const isSettingsOpen = atom({ plugin: 'echo', key: 'isSettingsOpen' } as const, false)
// Postęp pierwszej instalacji (Python, Piper) i uruchamiania serwera.
const setup = atom(
  { plugin: 'echo', key: 'setup' } as const,
  { phase: 'idle', message: '', params: {} },
  { shape: 'setup-2' },
)
// Do kiedy (ms) pasek czeka na serwer po starcie albo restarcie, zamiast pokazywać „Uruchom” (0 = nie czeka).
const serverGraceUntil = atom({ plugin: 'echo', key: 'serverGraceUntil' } as const, 0)
// Wskaźnik czytania w odpowiedziach; zmienia się tylko przy zmianie sekcji, więc wiadomości nie przerysowują się co chwilę.
const readingMarker = atom({ plugin: 'echo', key: 'readingMarker' } as const, null, { shape: 'marker-4' })
// Język interfejsu Echo (kod ISO); domyślnie angielski.
const uiLanguage = atom({ plugin: 'echo', key: 'uiLanguage' } as const, DEFAULT_UI_LANGUAGE)
// Czy użytkownik uruchomił Echo („Uruchom Echo” po pierwszej instalacji); trwa między sesjami ($.store).
// null = jeszcze nie wczytane ze $.store (pasek pokazuje wtedy „czekam na dane”, a nie ekran pierwszego uruchomienia)
const isActivated = atom({ plugin: 'echo', key: 'isActivated' } as const, null, { shape: 'activated-2' })
// Klucz w $.store z informacją, że Echo zostało uruchomione.
const ACTIVATED_STORE_KEY = 'activated'

// #region Odczyt (podczas rysowania)
export async function readStatus($: EngineInterface): Promise<EchoStatus | null> {
  return read($, status)
}

// Wskaźnik czytania (null = żadna odpowiedź nie jest oznaczona).
export async function readReadingMarker($: EngineInterface): Promise<EchoReadingMarker | null> {
  return read($, readingMarker)
}

// Czas (ms), do którego pasek czeka na serwer zamiast pokazywać „Uruchom”.
export async function readServerGraceUntil($: EngineInterface): Promise<number> {
  return read($, serverGraceUntil)
}

export async function readCatalog($: EngineInterface): Promise<EchoCatalogGroup[]> {
  return read($, catalog)
}

export async function readExpandedLanguage($: EngineInterface): Promise<string> {
  return read($, expandedLanguage)
}

export async function readExpandedModel($: EngineInterface): Promise<string> {
  return read($, expandedModel)
}

export async function readIsSettingsOpen($: EngineInterface): Promise<boolean> {
  return read($, isSettingsOpen)
}

export async function readSetup($: EngineInterface): Promise<EchoSetup> {
  return read($, setup)
}

// Czyta język interfejsu i ustawia go dla t(); wywoływane na początku rysowania i obsługi komend.
export async function applyUiLanguage($: EngineInterface): Promise<string> {
  const code = await read($, uiLanguage)
  useUiLanguage(code)
  return code
}

// #endregion

// #region Zapis (z obsługi zdarzeń i kliknięć)
// Zapisuje stan serwera.
export async function writeStatus($: EngineInterface, value: EchoStatus | null): Promise<void> {
  await update($, status, () => value)
}

// Zapisuje katalog języków.
export async function writeCatalog($: EngineInterface, value: EchoCatalogGroup[]): Promise<void> {
  await update($, catalog, () => value)
}

// Rozwija język w panelu albo zwija, gdy był rozwinięty.
export async function toggleExpandedLanguage($: EngineInterface, code: string): Promise<void> {
  await update($, expandedLanguage, current => (current === code ? '' : code))
}

// Rozwija listę lektorów modelu albo ją zwija.
export async function toggleExpandedModel($: EngineInterface, model: string): Promise<void> {
  await update($, expandedModel, current => (current === model ? '' : model))
}

// Zapisuje, czy panel ustawień jest otwarty (podświetla ⚙ na pasku).
export async function writeSettingsOpen($: EngineInterface, isOpen: boolean): Promise<void> {
  await update($, isSettingsOpen, () => isOpen)
}

// Zapisuje wskaźnik czytania (przerysowuje odpowiedzi, które go czytają).
export async function writeReadingMarker($: EngineInterface, value: EchoReadingMarker | null): Promise<void> {
  await update($, readingMarker, () => value)
}

// Ustawia czas oczekiwania na serwer (0 = koniec czekania, pasek pokazuje „Uruchom”).
export async function writeServerGraceUntil($: EngineInterface, value: number): Promise<void> {
  await update($, serverGraceUntil, () => value)
}

// Ustawia postęp instalacji widoczny na pasku.
export async function writeSetup($: EngineInterface, value: EchoSetup): Promise<void> {
  await update($, setup, () => value)
}

// Zmienia język interfejsu i zapamiętuje go na kolejne sesje.
export async function writeUiLanguage($: EngineInterface, code: string): Promise<void> {
  await update($, uiLanguage, () => code)
  await $.store.set(UI_LANGUAGE_STORE_KEY, code)
  useUiLanguage(code)
}

// Na starcie sesji wczytuje zapamiętany język interfejsu; bez wyboru użytkownika - startowy (startup.json).
export async function loadUiLanguage($: EngineInterface, startupCode?: string): Promise<void> {
  const saved = await $.store.get(UI_LANGUAGE_STORE_KEY)
  const code = typeof saved === 'string' ? saved : (startupCode ?? DEFAULT_UI_LANGUAGE)
  await update($, uiLanguage, () => code)
  useUiLanguage(code)
}

// Czy Echo jest uruchomione (czyta odpowiedzi i dopisuje zdanie do instrukcji Claude'a):
// true / false, albo null, gdy stan nie jest jeszcze wczytany ze $.store.
export async function readIsActivated($: EngineInterface): Promise<boolean | null> {
  return read($, isActivated)
}

// Na starcie sesji wczytuje, czy Echo było już uruchomione (po pierwszej instalacji: nie).
export async function loadActivation($: EngineInterface): Promise<void> {
  const saved = await $.store.get(ACTIVATED_STORE_KEY)
  await update($, isActivated, () => saved === true)
}

// „Uruchom Echo”: zapamiętuje uruchomienie na kolejne sesje.
export async function writeActivated($: EngineInterface): Promise<void> {
  await update($, isActivated, () => true)
  await $.store.set(ACTIVATED_STORE_KEY, true)
}

// #endregion
