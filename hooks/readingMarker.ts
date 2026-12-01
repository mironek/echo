// Wskaźnik czytania w odpowiedzi: podział Markdownu na bloki (tak samo jak serwer, text.py → splitBlocks)
// i oznaczenie czytanego fragmentu: kursywa, linie albo strzałka w tekście (rysuje Claude Code) albo kolor (rysuje Echo).

import type { EchoReadingMarker, EchoStatus } from '../types'
import { READING_ARROW, READING_BASE_TEXT_COLOR, READING_COLOR_ENABLED, READING_TINT } from './config'
import { visualColor } from './visualizer'

// #region Bloki

// Jeden blok Markdownu wiadomości z jego położeniem w tekście.
export type MarkdownBlock = { start: number; text: string }

// Dzieli Markdown na bloki po pustych liniach; blok kodu ``` zostaje w całości (jak splitBlocks na serwerze).
export function splitBlocks(markdown: string): MarkdownBlock[] {
  const blocks: MarkdownBlock[] = []
  let current: string[] = []
  let currentStart = 0
  let isInFence = false
  let offset = 0
  for (const line of markdown.split('\n')) {
    if (line.trim() === '' && !isInFence) {
      if (current.length > 0) blocks.push({ start: currentStart, text: current.join('\n') })
      current = []
    } else {
      if (current.length === 0) currentStart = offset
      current.push(line)
      if (line.trim().startsWith('```')) isInFence = !isInFence
    }
    offset += line.length + 1
  }
  if (current.length > 0) blocks.push({ start: currentStart, text: current.join('\n') })
  return blocks
}

// Czy blok to czytany fragment: jego tekst z pojedynczymi spacjami zaczyna się od klucza z serwera.
export function isMarkedBlock(block: string, keys: readonly string[]): boolean {
  const normalized = block.trim().split(/\s+/).join(' ')
  return keys.some(key => key !== '' && normalized.startsWith(key))
}

// #endregion

// #region Kolor

// Miesza dwa kolory #rrggbb: share = udział drugiego (0 = pierwszy, 1 = drugi).
export function mixColors(first: string, second: string, share: number): string {
  const channels = (hex: string) => [1, 3, 5].map(at => Number.parseInt(hex.slice(at, at + 2), 16))
  const a = channels(first)
  const b = channels(second)
  if (a.length !== 3 || b.length !== 3 || [...a, ...b].some(Number.isNaN)) return second
  return `#${a.map((value, index) => Math.round(value + ((b[index] ?? value) - value) * share).toString(16).padStart(2, '0')).join('')}`
}

// #endregion

// #region Plan rysowania

// Wiadomość podzielona wokół czytanego fragmentu (części puste, gdy fragment stoi na początku lub końcu)
// i - dla kursywy, linii i strzałki - cały tekst z oznaczonym fragmentem, który rysuje Claude Code.
export type MarkerPlan = {
  mode: EchoReadingMarker['mode']
  before: string
  marked: string
  after: string
  text: string
  tint: string
}

// Znacznik listy, nagłówka albo cytatu na początku linii: kursywa i strzałka stają za nim, żeby Markdown się nie zepsuł.
const LINE_PREFIX = /^(\s*(?:[-*+]|\d+[.)])\s+|\s*#{1,6}\s+|\s*>\s*)?/

// Wskaźnik ze stanu serwera: klucze czytanej sekcji, rodzaj i zabarwienie; null, gdy nic nie jest czytane albo wyłączony.
export function readingMarkerOf(s: EchoStatus | null): EchoReadingMarker | null {
  if (s === null || !s.reading || s.reading.length === 0) return null
  // „Kolor” jest wyłączony (READING_COLOR_ENABLED): zapisany wcześniej w ustawieniach działa jak kursywa.
  const mode = s.readingIndicator === 'color' && !READING_COLOR_ENABLED ? 'italic' : s.readingIndicator
  if (mode !== 'italic' && mode !== 'lines' && mode !== 'color' && mode !== 'arrow') return null
  const tint = mixColors(READING_BASE_TEXT_COLOR, visualColor(s.visualizerColor), READING_TINT)
  return { keys: s.reading, mode, tint }
}

// Linia Markdownu w kursywie: *treść* za znacznikiem listy/nagłówka; kursywa w środku znika (już jest pochyła).
export function italicLine(line: string): string {
  const prefix = LINE_PREFIX.exec(line)?.[0] ?? ''
  const content = line
    .slice(prefix.length)
    .trim()
    .replace(/(^|[^*])\*([^*\n]+)\*(?!\*)/g, '$1$2')
    .replace(/(^|\W)_([^_\n]+)_(?=\W|$)/g, '$1$2')
  if (content === '' || content.startsWith('|')) return line
  return `${prefix}*${content}*`
}

// Fragment w kursywie, linia po linii; bloki kodu i tabele zostają bez zmian.
export function italicText(markdown: string): string {
  let isInFence = false
  return markdown
    .split('\n')
    .map(line => {
      const isFence = line.trim().startsWith('```')
      const isCode = isInFence || isFence
      if (isFence) isInFence = !isInFence
      return isCode || line.trim() === '' || line.trim().startsWith('|') ? line : italicLine(line)
    })
    .join('\n')
}

// Fragment ze strzałką na początku (za znacznikiem listy albo nagłówka).
function arrowText(markdown: string): string {
  const prefix = LINE_PREFIX.exec(markdown)?.[0] ?? ''
  return `${markdown.slice(0, prefix.length)}${READING_ARROW} ${markdown.slice(prefix.length)}`
}

// Fragment między liniami poziomymi Markdownu (puste linie wokół, żeby `---` nie zrobiło z tekstu nagłówka).
function linesText(markdown: string): string {
  return `---\n\n${markdown}\n\n---`
}

// Fragment oznaczony w wybranym trybie (kolor rysuje Echo, więc tekst zostaje bez zmian).
function markedText(fragment: string, mode: EchoReadingMarker['mode']): string {
  if (mode === 'italic') return italicText(fragment)
  if (mode === 'lines') return linesText(fragment)
  if (mode === 'arrow') return arrowText(fragment)
  return fragment
}

// Plan dla jednej wiadomości; null, gdy nie zawiera czytanej sekcji (wtedy rysuje się zwyczajnie).
export function markerPlan(marker: EchoReadingMarker | null, text: string): MarkerPlan | null {
  if (marker === null) return null
  const blocks = splitBlocks(text)
  const marked = blocks.filter(block => isMarkedBlock(block.text, marker.keys))
  const first = marked[0]
  const last = marked[marked.length - 1]
  if (first === undefined || last === undefined) return null
  const end = last.start + last.text.length
  const fragment = text.slice(first.start, end)
  const changed = markedText(fragment, marker.mode)
  return {
    mode: marker.mode,
    before: text.slice(0, first.start).trimEnd(),
    marked: fragment,
    after: text.slice(end).trimStart(),
    text: `${text.slice(0, first.start)}${changed}${text.slice(end)}`,
    tint: marker.tint,
  }
}

// #endregion
