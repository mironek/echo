// Odtwarzacz na pasku: ⏹, ❮ ▶/⏸ ❯ (jak klawisze 0, 4 5 6 numpada), lista sekcji (wyrównana do lewej, przy strzałkach), tryb autoczytania i głośnik (wyciszenie); tempo jest w ustawieniach.
// Nieaktywny przycisk jest rysowany bez tła i ramki (plain), z przygaszonym tekstem - w modach nie ma opacity
// ani stanu disabled. Każdy przycisk stoi w polu o tej samej stałej szerokości, więc zmiana stanu niczego nie przesuwa.

import type { ElementTable, EngineInterface } from 'claude-code'

import type { EchoStatus } from '../../types'
import {
  NEXT_ICON,
  PAUSE_ICON,
  PAUSE_ICON_PAD,
  PAUSE_ICON_SIZE,
  PLAY_ICON,
  PREV_ICON,
  READING_MODES,
  SOUND_OFF_COLOR,
  SOUND_OFF_ICON,
  SOUND_ON_COLOR,
  SOUND_ICON_SIZE,
  SOUND_ON_ICON,
  STOP_ICON,
} from '../config'
import { t } from '../i18n'
import { readingModeOf, sectionCounter, sectionLabel } from '../labels'
import { control } from '../server'
import { styles } from '../styles'

type IconButtonProps = {
  id: string
  icon: string
  isEnabled: boolean
  onPress: () => void
  variant?: 'primary' | 'secondary'
  // Rozmiar ikony, gdy znak ma być mniejszy (np. ⏸ z czcionki zapasowej); domyślnie rozmiar tekstu.
  size?: 'caption' | 'footnote' | 'body' | 'heading'
  // Odstęp za ikoną (zwykła czcionka): przesuwa w lewo znak, który w swoim polu stoi za bardzo w prawo.
  padRight?: string
}

// Przycisk z jedną ikoną (⏹ ▶ ❮ ❯ ⚙ ?): wszystkie w tym samym polu o stałej szerokości. Tło przycisku dopasowuje się
// do znaku (przycisk przyjmuje tylko tekst, bez pola o stałej szerokości), więc ikona jest w czcionce o stałej szerokości.
// Aktywny ma tło (wariant), nieaktywny jest bez tła i przygaszony.
export function IconButton(ui: ElementTable, { id, icon, isEnabled, onPress, variant = 'secondary', size, padRight }: IconButtonProps) {
  const { Box, Button, Text } = ui
  return (
    <Box key={id + '-slot'} {...styles.iconSlot}>
      {isEnabled ? (
        <Button key={id} variant={variant} onPress={onPress}>
          <Text mono size={size}>
            {icon}
            {padRight && <Text mono={false}>{padRight}</Text>}
          </Text>
        </Button>
      ) : (
        <Button key={id} plain dimColor onPress={() => undefined}>
          <Text mono size={size} {...styles.disabledText}>
            {icon}
            {padRight && <Text mono={false}>{padRight}</Text>}
          </Text>
        </Button>
      )}
    </Box>
  )
}

// Lista sekcji tuż za ❮ ❯: numer i początek tekstu. Wybór w trakcie czytania od razu czyta wybraną sekcję,
// inaczej tylko ją ustawia (bez odtwarzania). Bez sekcji: przygaszony licznik „0/0”. Pole ma stałą szerokość
// (SECTION_SLOT_WIDTH): lista rośnie z tekstem w czcionce proporcjonalnej, więc bez tego pasek skakał.
function SectionSelect(ui: ElementTable, $: EngineInterface, s: EchoStatus) {
  const { Box, Select, Text } = ui
  return (
    <Box key="section-slot" {...styles.sectionSlot}>
      {s.total === 0 ? (
        <Text key="section" size="footnote" mono {...styles.disabledText}>
          {sectionCounter(0, 0)}
        </Text>
      ) : ( 
        <Select
          key="section"
          options={Array.from({ length: s.total }, (_, index) => ({ value: String(index), label: sectionLabel(s, index) }))}
          value={String(Math.min(s.index, s.total - 1))}
          onSelect={value => void control($, '/goto', { index: Number(value) })}
        />
      )}
    </Box>
  )
}

// Tryb autoczytania za listą sekcji: etykieta „Czytanie” i ta sama lista co w ustawieniach (zmiana na bieżąco z paska).
function ReadingModeSelect(ui: ElementTable, $: EngineInterface, s: EchoStatus) {
  const { Box, Select, Text } = ui
  return (
    <Box key="bar-reading-mode-group" {...styles.labeledControl}>
      {/* Wąska twarda spacja za dwukropkiem: lista stała tuż przy etykiecie. */}
      <Text dimColor>{`${t('bar.readingMode')}\u202F`}</Text>
      <Select
        key="bar-reading-mode"
        options={READING_MODES.map(mode => ({ value: mode, label: t(`mode.${mode}`) }))}
        value={readingModeOf(s)}
        onSelect={mode => void control($, '/config', { readingMode: mode })}
      />
    </Box>
  )
}

// Głośnik za listą trybów: przełącza wyciszenie. 🔊 = Echo gra jak zwykle; 🔇 =
// wyciszone: samo nic nie czyta i nie gra dźwięku wyniku (tryb się nie zmienia), ▶ dalej czyta.
function MuteToggle(ui: ElementTable, $: EngineInterface, s: EchoStatus) {
  const { Box, Button, Text } = ui
  const isMuted = s.muted === true
  return (
    <Box key="mute-slot" {...styles.soundSlot}>
      <Button key="mute" plain onPress={() => void control($, '/config', { muted: !isMuted })}>
        <Text color={isMuted ? SOUND_OFF_COLOR : SOUND_ON_COLOR} size={SOUND_ICON_SIZE}>
          {isMuted ? SOUND_OFF_ICON : SOUND_ON_ICON}
        </Text>
      </Button>
    </Box>
  )
}

// Rysuje przyciski odtwarzacza dla bieżącego stanu serwera.
export function PlayerControls(ui: ElementTable, $: EngineInterface, s: EchoStatus) {
  const { Box } = ui
  const hasText = s.total > 0
  // Gdy nic nie gra i sekcji jest kilka, ❮ i ❯ zawijają się w kółko (z pierwszej na ostatnią i odwrotnie).
  const canWrap = s.total > 1 && s.state !== 'speaking'

  return [
    <Box key="transport-group" {...styles.transportGroup}>
      {IconButton(ui, {
        id: 'stop',
        icon: STOP_ICON,
        isEnabled: s.state !== 'idle',
        onPress: () => void control($, '/stop'),
      })}
      {/* ❮ ▶ ❯ obok siebie, jak klawisze 4 5 6 numpada (0 = ⏹ po lewej). */}
      <Box key="nav-group" {...styles.buttonGroup}>
        {IconButton(ui, {
          id: 'prev',
          icon: PREV_ICON,
          isEnabled: hasText && (s.index > 0 || canWrap),
          onPress: () => void control($, '/prev'),
        })}
        {IconButton(ui, {
          id: 'play',
          icon: s.state === 'speaking' ? PAUSE_ICON : PLAY_ICON,
          size: s.state === 'speaking' ? PAUSE_ICON_SIZE : undefined,
          padRight: s.state === 'speaking' ? PAUSE_ICON_PAD : undefined,
          isEnabled: hasText,
          onPress: () => void control($, '/play'),
          variant: 'primary',
        })}
        {IconButton(ui, {
          id: 'next',
          icon: NEXT_ICON,
          isEnabled: hasText && (s.index < s.total - 1 || canWrap),
          onPress: () => void control($, '/next'),
        })}
      </Box>
    </Box>,
    SectionSelect(ui, $, s),
    ReadingModeSelect(ui, $, s),
    MuteToggle(ui, $, s),
  ]
}
