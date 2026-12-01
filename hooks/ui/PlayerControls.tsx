// Odtwarzacz na pasku: ⏹, ▶/⏸, ❮ ❯ i lista sekcji (wyrównana do lewej, przy strzałkach); tempo i tryb są w ustawieniach.
// Nieaktywny przycisk jest rysowany bez tła i ramki (plain), z przygaszonym tekstem - w modach nie ma opacity
// ani stanu disabled. Każdy przycisk stoi w polu o tej samej stałej szerokości, więc zmiana stanu niczego nie przesuwa.

import type { ElementTable, EngineInterface } from 'claude-code'

import type { EchoStatus } from '../../types'
import { NEXT_ICON, PAUSE_ICON, PLAY_ICON, PREV_ICON, SECTION_SELECT_EXTRA_WIDTH, STOP_ICON } from '../config'
import { sectionCounter, sectionLabel, sectionLabelWidth } from '../labels'
import { control } from '../server'
import { styles } from '../styles'

type IconButtonProps = {
  id: string
  icon: string
  isEnabled: boolean
  onPress: () => void
  variant?: 'primary' | 'secondary'
}

// Przycisk z jedną ikoną (⏹ ▶ ❮ ❯ ⚙ ?): wszystkie w tym samym polu o stałej szerokości. Tło przycisku dopasowuje się
// do znaku (przycisk przyjmuje tylko tekst, bez pola o stałej szerokości), więc ikona jest w czcionce o stałej szerokości.
// Aktywny ma tło (wariant), nieaktywny jest bez tła i przygaszony.
export function IconButton(ui: ElementTable, { id, icon, isEnabled, onPress, variant = 'secondary' }: IconButtonProps) {
  const { Box, Button, Text } = ui
  return (
    <Box key={id + '-slot'} {...styles.iconSlot}>
      {isEnabled ? (
        <Button key={id} variant={variant} onPress={onPress}>
          <Text mono>{icon}</Text>
        </Button>
      ) : (
        <Button key={id} plain dimColor onPress={() => undefined}>
          <Text mono {...styles.disabledText}>
            {icon}
          </Text>
        </Button>
      )}
    </Box>
  )
}

// Lista sekcji tuż za ❮ ❯: numer i początek tekstu. Wybór w trakcie czytania od razu czyta wybraną sekcję,
// inaczej tylko ją ustawia (bez odtwarzania). Bez sekcji: przygaszony licznik „0/0”. Stała szerokość miejsca:
// na desktopie czcionka jest proporcjonalna, więc etykiety o tej samej liczbie znaków mają różną szerokość.
function SectionSelect(ui: ElementTable, $: EngineInterface, s: EchoStatus) {
  const { Box, Select, Text } = ui
  const width = sectionLabelWidth() + SECTION_SELECT_EXTRA_WIDTH
  return (
    <Box key="section-slot" {...styles.sectionSlot} width={width} minWidth={width}>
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
      {IconButton(ui, {
        id: 'play',
        icon: s.state === 'speaking' ? PAUSE_ICON : PLAY_ICON,
        isEnabled: hasText,
        onPress: () => void control($, '/play'),
        variant: 'primary',
      })}
      <Box key="nav-group" {...styles.buttonGroup}>
        {IconButton(ui, {
          id: 'prev',
          icon: PREV_ICON,
          isEnabled: hasText && (s.index > 0 || canWrap),
          onPress: () => void control($, '/prev'),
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
  ]
}
