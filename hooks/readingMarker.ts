// Wskaźnik czytania w odpowiedzi: podział Markdownu na bloki (tak samo jak serwer, text.py → splitBlocks)
// i oznaczenie czytanego fragmentu: kursywa, linie albo strzałka w tekście (rysuje Claude Code) albo kolor (rysuje Echo).

import type { EchoReadingMarker, EchoStatus } from '../types'
import { READING_ARROW, READING_BASE_TEXT_COLOR, READING_COLOR_ENABLED, READING_TINT } from './config'
import { visualColor } from './visualizer'

// #region Bloki

// Jeden blok Markdownu wiadomości z jego położeniem w tekście.
export type MarkdownBlock = { start: number; text: string }

// Linie, od których zaczyna się nowy blok (te same wzorce co w server/echo_tts/text.py).
const HEADING_LINE = /^\s{0,3}#{1,6}\s/
const LIST_ITEM_LINE = /^\s*(?:[-*+]|\d+[.)])\s+/
const TABLE_ROW_LINE = /^\s*\|/
const TABLE_SEPARATOR_LINE = /^\s*\|?[\s:|]*-[\s:|-]*$/

// Dzieli Markdown na bloki: akapity (po pustych liniach), każdy nagłówek, każdy punkt listy (także zagnieżdżony)
// i każdy wiersz tabeli (separator zostaje przy nagłówku tabeli); blok kodu ``` w całości i osobno
// (jak splitBlocks na serwerze).
export function splitBlocks(markdown: string): MarkdownBlock[] {
  const blocks: MarkdownBlock[] = []
  let current: string[] = []
  let currentStart = 0
  let isInFence = false
  let offset = 0
  const flush = () => {
    if (current.length > 0) blocks.push({ start: currentStart, text: current.join('\n') })
    current = []
  }
  const append = (line: string, lineStart: number) => {
    if (current.length === 0) currentStart = lineStart
    current.push(line)
  }
  for (const line of markdown.split('\n')) {
    const lineStart = offset
    offset += line.length + 1
    if (isInFence) {
      append(line, lineStart)
      if (line.trim().startsWith('```')) {
        isInFence = false
        flush()
      }
      continue
    }
    if (line.trim() === '') {
      flush()
      continue
    }
    const isTableBlock = current.length > 0 && TABLE_ROW_LINE.test(current[0] ?? '')
    if (HEADING_LINE.test(line)) {
      flush()
      blocks.push({ start: lineStart, text: line })
      continue
    }
    if (isTableBlock && TABLE_SEPARATOR_LINE.test(line) && line.includes('|')) {
      append(line, lineStart)
      continue
    }
    if (LIST_ITEM_LINE.test(line) || TABLE_ROW_LINE.test(line) || isTableBlock) flush()
    append(line, lineStart)
    if (line.trim().startsWith('```')) isInFence = true
  }
  flush()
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

// Wiersz tabeli ze strzałką w pierwszej komórce (przed „|” rozbiłaby tabelę).
function tableArrowText(markdown: string): string {
  return markdown.replace(/^(\s*\|\s*)/, `$1${READING_ARROW} `)
}

// Wiersze tabeli w kursywie: treść każdej niepustej komórki (wiersz separatora bez zmian).
function tableItalicText(markdown: string): string {
  return markdown
    .split('\n')
    .map(line =>
      TABLE_SEPARATOR_LINE.test(line)
        ? line
        : line.replace(/\|([^|]+)(?=\|)/g, (cell, content: string) =>
            content.trim() === '' ? cell : `| *${content.trim()}* `,
          ),
    )
    .join('\n')
}

// Fragment między liniami poziomymi Markdownu. Puste linie z obu stron każdej kreski, bo bloki (np. punkty listy)
// mogą stać tuż pod sobą, a `---` zaraz pod tekstem zrobiłoby z niego nagłówek.
function linesText(markdown: string): string {
  return `\n\n---\n\n${markdown}\n\n---\n\n`
}

// Fragment oznaczony w wybranym trybie (kolor rysuje Echo, więc tekst zostaje bez zmian). W tabeli linie poziome
// rozbiłyby tabelę, więc zamiast nich jest strzałka.
function markedText(fragment: string, mode: EchoReadingMarker['mode']): string {
  if (TABLE_ROW_LINE.test(fragment)) {
    if (mode === 'italic') return tableItalicText(fragment)
    if (mode === 'lines' || mode === 'arrow') return tableArrowText(fragment)
    return fragment
  }
  if (mode === 'italic') return italicText(fragment)
  if (mode === 'lines') return linesText(fragment)
  if (mode === 'arrow') return arrowText(fragment)
  return fragment
}

// Plan dla jednej wiadomości; null, gdy nie zawiera czytanej sekcji (wtedy rysuje się zwyczajnie).
export function markerPlan(marker: EchoReadingMarker | null, text: string): MarkerPlan | null {
  if (marker === null) return null
  const blocks = splitBlocks(text)
  // Pierwszy pasujący blok i kolejne pasujące tuż za nim (przy krótkich blokach ten sam początek, np. „- OK”,
  // może się powtórzyć dalej w tekście - wtedy nie zaznaczamy wszystkiego pomiędzy).
  const firstIndex = blocks.findIndex(block => isMarkedBlock(block.text, marker.keys))
  if (firstIndex < 0) return null
  let lastIndex = firstIndex
  while (lastIndex + 1 < blocks.length && isMarkedBlock(blocks[lastIndex + 1]?.text ?? '', marker.keys)) lastIndex++
  const first = blocks[firstIndex]
  const last = blocks[lastIndex]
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
