// Odpowiedź w czacie w trybie „Kolor” wskaźnika czytania: czytany fragment zabarwiony w stronę koloru wizualizacji,
// reszta jako Markdown. Kursywę, linie i strzałkę rysuje sam Claude Code (zmieniony tekst, register.tsx).
// Tryb wyłączony (READING_COLOR_ENABLED w config.ts) - zostawiony na przyszłość, opis powodu tam.

import type { ElementTable, RenderChildren } from 'claude-code'

import type { MarkerPlan } from '../readingMarker'
import { styles } from '../styles'

// Fragmenty Markdownu w linii: `kod`, **pogrubienie**, *kursywa* / _kursywa_, [opis](adres) i goły adres (http, https, www).
const INLINE =
  /`([^`]+)`|\*\*([^*]+)\*\*|__([^_]+)__|\*([^*]+)\*|_([^_]+)_|\[([^\]]+)\]\(([^)\s]*)\)|(https?:\/\/[^\s<>()[\]`]+|www\.[^\s<>()[\]`]+)/g
// Znaki końca zdania doklejone do gołego adresu (nie należą do linku).
const URL_TRAILING = /[.,;:!?'"”’)]+$/
// Znak przed linią cytatu (zamiast szarej kreski, którą rysuje Markdown).
const QUOTE_BAR = '│'

// #region Kolor

// Goły adres jako klikalny link; kropka czy przecinek na końcu zostają zwykłym tekstem.
function BareLink(ui: ElementTable, key: string, raw: string): RenderChildren[] {
  const { Link } = ui
  const url = raw.replace(URL_TRAILING, '')
  const tail = raw.slice(url.length)
  const href = url.startsWith('www.') ? `https://${url}` : url
  const link = <Link key={key} href={href} label={url} />
  return tail === '' ? [link] : [link, tail]
}

// Jedna linia Markdownu jako zabarwiony tekst: style zostają, linki (też gołe adresy) są klikalne.
function TintedLine(ui: ElementTable, key: string, line: string, color: string) {
  const { Link, Text } = ui
  const runs: RenderChildren[] = []
  let position = 0
  let index = 0
  for (const match of line.matchAll(INLINE)) {
    if (match.index > position) runs.push(line.slice(position, match.index))
    const [, code, bold, boldAlt, italic, italicAlt, label, href, bare] = match
    const runKey = `${key}-${index++}`
    if (code !== undefined) runs.push(<Text key={runKey} mono>{code}</Text>)
    else if (bold !== undefined || boldAlt !== undefined) runs.push(<Text key={runKey} bold>{bold ?? boldAlt ?? ''}</Text>)
    else if (italic !== undefined || italicAlt !== undefined) runs.push(<Text key={runKey} italic>{italic ?? italicAlt ?? ''}</Text>)
    else if (bare !== undefined) runs.push(...BareLink(ui, runKey, bare))
    else runs.push(<Link key={runKey} href={href ?? ''} label={label ?? ''} />)
    position = match.index + match[0].length
  }
  if (position < line.length) runs.push(line.slice(position))
  return (
    <Text key={key} color={color} size="body">
      {runs}
    </Text>
  )
}

// Linia cytatu: szara kreska po lewej i zabarwiony tekst obok.
function QuoteLine(ui: ElementTable, key: string, line: string, color: string) {
  const { Box, Text } = ui
  return (
    <Box key={key} {...styles.quoteRow}>
      <Text key={`${key}-bar`} dimColor>
        {QUOTE_BAR}
      </Text>
      {TintedLine(ui, `${key}-text`, line, color)}
    </Box>
  )
}

// Czytany fragment w kolorze: nagłówki pogrubione, punkty listy jako „•”, cytaty z kreską; akapity z odstępem.
function TintedText(ui: ElementTable, text: string, color: string) {
  const { Box } = ui
  const paragraphs = text.split(/\n\s*\n/).map((paragraph, paragraphIndex) => {
    const lines = paragraph.split('\n').map((raw, lineIndex) => {
      const key = `tinted-${paragraphIndex}-${lineIndex}`
      const quote = /^\s*>\s?(.*)$/.exec(raw)
      if (quote) return QuoteLine(ui, key, quote[1] ?? '', color)
      const heading = /^\s*#{1,6}\s+(.*)$/.exec(raw)
      const line = (heading ? `**${heading[1] ?? ''}**` : raw).replace(/^(\s*)[-*+]\s+/, '$1• ')
      return TintedLine(ui, key, line, color)
    })
    return (
      <Box key={`tinted-${paragraphIndex}`} flexDirection="column">
        {lines}
      </Box>
    )
  })
  return (
    <Box key="tinted" {...styles.tintedBody}>
      {paragraphs}
    </Box>
  )
}

// #endregion

// #region Wiadomość

// Cała wiadomość w trybie „Kolor”: części przed i po jako Markdown, czytany fragment zabarwiony.
// Claude Code wyświetla tylko jeden swój rysunek na wiadomość, więc w tym trybie rysuje ją w całości Echo.
export function ReadingMessage(ui: ElementTable, plan: MarkerPlan) {
  const { Box, Markdown } = ui
  return (
    <Box key="reading-message" {...styles.tintedBody}>
      {plan.before !== '' && <Markdown key="before" text={plan.before} />}
      {TintedText(ui, plan.marked, plan.tint)}
      {plan.after !== '' && <Markdown key="after" text={plan.after} />}
    </Box>
  )
}

// #endregion
