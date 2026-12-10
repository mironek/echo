// Panel ustawień (⚙) obok czatu jako tabela w grupach. Ogólne: interfejs, wersja z przyciskiem aktualizacji. Czytanie: głos („+ Dodaj głos” do panelu
// języków), lektor, tempo, tryb czytania, wskaźnik czytania, wymowa angielska, ścieżki, linki, pamięć.
// Dyktowanie (serwer na Windows): dyktowanie z klawisza, klawisz, klawisz wysyłania. Nawigacja (serwer na Windows):
// włączenie, klawisze czterech ról i zakres. Dodatki: dźwięki, wizualizacja, kolor.
// Panel przewija się sam, więc pasek nad polem wpisywania zostaje zawsze widoczny.

import type { ElementTable, EngineInterface, RenderChildren } from 'claude-code'

import type { EchoStatus } from '../../types'
import { changeUiLanguage } from '../commands'
import {
  DEFAULT_LINK_READING,
  DICTATION_SCOPES,
  DEFAULT_MARK,
  DEFAULT_PATH_READING,
  DEFAULT_READING_INDICATOR,
  LINK_READING_MODES,
  MEMORY_DAYS_OPTIONS,
  PATH_READING_MODES,
  READING_MODES,
  READING_INDICATORS,
  SETTINGS_HEADER_RULE,
  SETTINGS_HEADER_RULE_LENGTH,
  SETTINGS_LABEL_GAP,
  SPEED_OPTIONS,
  VISUAL_COLORS,
} from '../config'
import { UI_LANGUAGES, t, tPlural, uiLanguage } from '../i18n'
import {
  currentVoiceOf,
  languageLabel,
  modelLabel,
  modelOf,
  modelsOf,
  readingModeOf,
  soundPackLabel,
  speakersOf,
  voiceLabel,
} from '../labels'
import { switchToLanguagesPane } from '../panes'
import { callServer, clearMemory, control } from '../server'
import type { MessageKey } from '../locales/en'
import { pluginEnv } from '../setup'
import { applyUiLanguage, readStatus } from '../state'
import { updateEchoFromButton } from '../update'
import { styles } from '../styles'
import { VISUALIZER_KINDS } from '../visualizer'

const VOICE_PREFIX = 'voice:'
// Wartość listy „Dźwięki”, która wyłącza sygnały.
const SOUNDS_OFF = 'off'

// Etykieta opcji z kropką ● przy domyślnym głosie (opcje list są zwykłym tekstem, więc kropka ma kolor tekstu).
function markDefault(label: string, isDefault: boolean): string {
  return isDefault ? `${DEFAULT_MARK} ${label}` : label
}

// Opcje listy „Głos”: Auto, potem każdy język (a przy kilku modelach osobno każdy model; lektorzy są na liście
// „Lektor”). Kropka ● oznacza domyślny głos języka - ten, którego używa Auto.
function voiceOptions(s: EchoStatus): { value: string; label: string }[] {
  const options = [{ value: 'auto', label: t('settings.voiceAuto') }]
  for (const one of s.languages) {
    const models = modelsOf(s, one.code)
    const name = languageLabel(s, one.code)
    const defaultVoice = currentVoiceOf(s, one.code)
    for (const model of models) {
      // Imię głosu zawsze widoczne (np. „English: Ryan”), także gdy język ma jeden głos - wiadomo, że to głos neuronowy.
      const label = `${name}: ${modelLabel(s, model)}`
      const isDefault = models.length > 1 && defaultVoice !== undefined && modelOf(defaultVoice) === model
      options.push({ value: VOICE_PREFIX + model, label: markDefault(label, isDefault) })
    }
  }
  return options
}

// Zapisuje głos dla jego języka i ustawia ten język na stałe.
function useVoice($: EngineInterface, voice: string): void {
  const code = voice.split('_')[0] ?? voice
  void control($, '/config', { language: code, voiceForLanguage: { [code]: voice } })
}

// Zapisuje wybór z listy „Głos”: Auto albo model (z zapamiętanym albo pierwszym lektorem).
function pickVoice($: EngineInterface, s: EchoStatus, value: string): void {
  if (value === 'auto') {
    void control($, '/config', { language: 'auto' })
    return
  }
  const model = value.slice(VOICE_PREFIX.length)
  const code = model.split('_')[0] ?? model
  const remembered = s.voiceForLanguage[code]
  const speakers = speakersOf(s, model)
  useVoice($, remembered && speakers.includes(remembered) ? remembered : (speakers[0] ?? model))
}

// Wyłącza sygnały albo włącza wybrany zestaw i od razu odgrywa jego próbkę.
function pickSounds($: EngineInterface, value: string): void {
  if (value === SOUNDS_OFF) {
    void control($, '/config', { soundCues: false })
    return
  }
  void control($, '/config', { soundCues: true, soundPack: value }).then(() =>
    callServer($, '/cue/preview', { pack: value }),
  )
}

// Opcje Tak/Nie dla przełączników.
function yesNoOptions(): { value: string; label: string }[] {
  return [
    { value: 'yes', label: t('settings.yes') },
    { value: 'no', label: t('settings.no') },
  ]
}

// Wiersz klawisza z przypisywaniem naciśnięciem: nazwa (albo „Brak”) i „Zmień”; w trakcie przypisywania prośba
// o naciśnięcie i „Anuluj”. Klawisz przypisuje serwer (tylko on odróżnia np. prawy Ctrl od lewego i Num Del od Delete)
// i zabiera go innej roli Echo, która go miała. target: 'key', 'send' albo rola skrótu ('prev', 'toggle'…).
function KeyRow(
  ui: ElementTable,
  $: EngineInterface,
  s: EchoStatus,
  target: string,
  label: string,
  labelWidth: number,
  keyLabel: string,
) {
  const { Button, Text } = ui
  const controls =
    s.capturingKey === target
      ? [
          <Text key={`${target}-press`}>{t('settings.pressKey')}</Text>,
          <Button key={`${target}-cancel`} label={t('settings.cancelKey')} onPress={() => void control($, '/dictation/capture', { cancel: true })} />,
        ]
      : [
          <Text key={`${target}-name`} dimColor={!keyLabel}>
            {keyLabel || t('settings.noKey')}
          </Text>,
          <Button key={`${target}-change`} label={t('settings.changeKey')} onPress={() => void control($, '/dictation/capture', { target })} />,
        ]
  return SettingsRow(ui, `${target}-key-row`, label, labelWidth, controls)
}

// Wiersze grupy „Dyktowanie” (tylko serwer na Windows): włączenie, klawisz dyktowania (przytrzymaj) i klawisz
// wysyłania (przytrzymaj przed puszczeniem klawisza dyktowania), nad nimi szary wiersz z objaśnieniem.
function DictationRows(ui: ElementTable, $: EngineInterface, s: EchoStatus, labelWidth: number, labels: Record<string, string>) {
  const { Box, Select, Text } = ui
  if (!s.keyDictationAvailable) return []
  const rows = [
    SettingsHeader(ui, 'dictation-header', t('settings.groupDictation')),
    SettingsRow(ui, 'key-dictation-row', labels.keyDictation ?? '', labelWidth, [
      <Select
        key="key-dictation"
        options={yesNoOptions()}
        value={s.keyDictation ? 'yes' : 'no'}
        onSelect={value => void control($, '/config', { keyDictation: value === 'yes' })}
      />,
    ]),
  ]
  if (!s.keyDictation) return rows
  rows.push(
    // Jedno zdanie, jak dyktować: szary wiersz na całą szerokość nad klawiszami.
    <Box key="dictation-note" {...styles.settingsNote}>
      <Text dimColor>{t('settings.dictationHowTo')}</Text>
    </Box>,
    KeyRow(ui, $, s, 'key', labels.dictationKey ?? '', labelWidth, s.dictationKeyName ?? ''),
    KeyRow(ui, $, s, 'send', labels.dictationSend ?? '', labelWidth, s.dictationSendKeyName ?? ''),
    SettingsRow(ui, 'dictation-scope-row', labels.dictationScope ?? '', labelWidth, [
      <Select
        key="dictation-scope"
        options={DICTATION_SCOPES.map(scope => ({ value: scope, label: t(`dictationScope.${scope}`) }))}
        value={s.dictationScope === 'global' ? 'global' : 'claude'}
        onSelect={value => void control($, '/config', { dictationScope: value })}
      />,
    ]),
  )
  return rows
}

// Role skrótów w kolejności przycisków paska (❮ ▶ ❯ ⏹, głośnik) i nazwy ich wierszy.
const SHORTCUT_ROLES = [
  { role: 'prev', label: 'settings.shortcutPrev' },
  { role: 'toggle', label: 'settings.shortcutToggle' },
  { role: 'next', label: 'settings.shortcutNext' },
  { role: 'stop', label: 'settings.shortcutStop' },
  { role: 'mute', label: 'settings.shortcutMute' },
] as const

// Wiersze grupy „Nawigacja” (tylko serwer na Windows): włączenie skrótów, a gdy włączone - klawisz
// każdej roli (przypisywany naciśnięciem) i zakres (tylko w Claude albo globalnie, jak przy dyktowaniu).
function ShortcutRows(ui: ElementTable, $: EngineInterface, s: EchoStatus, labelWidth: number, labels: Record<string, string>) {
  const { Select } = ui
  if (!s.keyShortcutsAvailable) return []
  const rows = [
    SettingsHeader(ui, 'shortcuts-header', t('settings.groupShortcuts')),
    SettingsRow(ui, 'key-shortcuts-row', labels.keyShortcuts ?? '', labelWidth, [
      <Select
        key="key-shortcuts"
        options={yesNoOptions()}
        value={s.keyShortcuts ? 'yes' : 'no'}
        onSelect={value => void control($, '/config', { keyShortcuts: value === 'yes' })}
      />,
    ]),
  ]
  if (!s.keyShortcuts) return rows
  rows.push(
    ...SHORTCUT_ROLES.map(({ role, label }) =>
      KeyRow(ui, $, s, role, t(label), labelWidth, s.shortcutKeyNames?.[role] ?? ''),
    ),
    SettingsRow(ui, 'shortcut-scope-row', labels.dictationScope ?? '', labelWidth, [
      <Select
        key="shortcut-scope"
        options={DICTATION_SCOPES.map(scope => ({ value: scope, label: t(`dictationScope.${scope}`) }))}
        value={s.shortcutScope === 'global' ? 'global' : 'claude'}
        onSelect={value => void control($, '/config', { shortcutScope: value })}
      />,
    ]),
  )
  return rows
}

// Jeden wiersz tabeli ustawień: nazwa w lewej kolumnie (stała szerokość), lista i ewentualny przycisk w prawej.
function SettingsRow(ui: ElementTable, key: string, label: string, labelWidth: number, controls: RenderChildren[]) {
  const { Box, Text } = ui
  return (
    <Box key={key} {...styles.row}>
      <Box key={`${key}-label`} {...styles.settingsLabel} width={labelWidth} minWidth={labelWidth}>
        <Text>{label}</Text>
      </Box>
      {controls}
    </Box>
  )
}

// Nagłówek grupy ustawień: nazwa i pozioma linia do końca panelu (linia z „─”, przycięta do szerokości, bo pole
// nie ma ramki tylko od góry albo od dołu).
function SettingsHeader(ui: ElementTable, key: string, title: string) {
  const { Box, Text } = ui
  return (
    <Box key={key} {...styles.settingsHeader}>
      <Text key={`${key}-title`} bold>
        {title}
      </Text>
      <Box key={`${key}-line`} {...styles.settingsHeaderLine}>
        <Text key={`${key}-rule`} dimColor wrap="clip">
          {SETTINGS_HEADER_RULE.repeat(SETTINGS_HEADER_RULE_LENGTH)}
        </Text>
      </Box>
    </Box>
  )
}

// Rysuje panel ustawień jako tabelę w grupach (Ogólne, Czytanie, Dyktowanie, Nawigacja, Dodatki): nazwa po lewej, wybór po prawej.
export function SettingsBlock(ui: ElementTable, $: EngineInterface, s: EchoStatus, version: string) {
  const { Box, Button, Select, Text } = ui
  const fixedVoice = s.language !== 'auto' ? currentVoiceOf(s, s.language) : undefined
  const fixedModel = fixedVoice ? modelOf(fixedVoice) : undefined
  const speakers = fixedModel ? speakersOf(s, fixedModel) : []
  const hasSpeakers = speakers.length > 1 && fixedVoice !== undefined
  const hasColor = s.visualizer !== 'off'

  // Szerokość lewej kolumny: najdłuższa nazwa w bieżącym języku interfejsu.
  const labels = {
    interface: t('settings.interfaceLanguage'),
    voice: t('settings.voice'),
    speaker: t('settings.speaker'),
    speed: t('settings.speed'),
    mode: t('settings.readingMode'),
    answerCue: t('settings.answerCue'),
    english: t('settings.englishPronunciation'),
    paths: t('settings.pathReading'),
    links: t('settings.linkReading'),
    announce: t('settings.announceLinks'),
    sounds: t('settings.sounds'),
    visualizer: t('settings.visualizer'),
    color: t('settings.visualizerColor'),
    indicator: t('settings.readingIndicator'),
    memory: t('settings.memory'),
    version: t('settings.version'),
    keyDictation: t('settings.keyDictation'),
    dictationKey: t('settings.dictationKey'),
    dictationSend: t('settings.dictationSend'),
    dictationScope: t('settings.dictationScope'),
    keyShortcuts: t('settings.keyShortcuts'),
    ...Object.fromEntries(SHORTCUT_ROLES.map(({ role, label }) => [`shortcut-${role}`, t(label)])),
  }
  const labelWidth = Math.max(...Object.values(labels).map(label => label.length)) + SETTINGS_LABEL_GAP

  return (
    <Box key="settings-block" {...styles.settingsBlock}>
      {SettingsHeader(ui, 'general-header', t('settings.groupGeneral'))}
      {SettingsRow(ui, 'interface-row', labels.interface, labelWidth, [
        <Select
          key="interface-language"
          options={UI_LANGUAGES.map(one => ({ value: one.code, label: one.name }))}
          value={uiLanguage()}
          onSelect={code => void changeUiLanguage($, code)}
        />,
      ])}
      {/* Wersja i ręczna aktualizacja (odświeżenie marketplace'u + aktualizacja wtyczki przez CLI). */}
      {SettingsRow(ui, 'version-row', labels.version, labelWidth, [<Text key="version-number">{version}</Text>])}
      {/* Osobny wiersz pod wersją, tak jak „+ Dodaj głos” pod głosem. */}
      {SettingsRow(ui, 'update-row', '', labelWidth, [
        <Button key="update" label={t('settings.checkUpdates')} onPress={() => void updateEchoFromButton($)} />,
      ])}
      {SettingsHeader(ui, 'reading-header', t('settings.groupReading'))}
      {SettingsRow(ui, 'voice-row', labels.voice, labelWidth, [
        <Select
          key="voice"
          options={voiceOptions(s)}
          value={fixedModel ? VOICE_PREFIX + fixedModel : 'auto'}
          onSelect={value => pickVoice($, s, value)}
        />,
      ])}
      {/* Osobny wiersz pod listą głosów: przy długiej nazwie głosu przycisk obok listy byłby niewidoczny. */}
      {SettingsRow(ui, 'add-voice-row', '', labelWidth, [
        <Button key="languages" label={`+ ${t('settings.addVoice')}`} onPress={() => void switchToLanguagesPane($)} />,
      ])}
      {hasSpeakers &&
        SettingsRow(ui, 'speaker-row', labels.speaker, labelWidth, [
          <Select
            key="speaker"
            options={speakers.map(voice => ({
              value: voice,
              label: markDefault(voiceLabel(voice), voice === s.voiceForLanguage[s.language]),
            }))}
            value={fixedVoice}
            onSelect={voice => useVoice($, voice)}
          />,
        ])}
      {SettingsRow(ui, 'speed-row', labels.speed, labelWidth, [
        <Select
          key="speed"
          options={SPEED_OPTIONS.map(one => ({ value: one, label: one + '×' }))}
          value={SPEED_OPTIONS.find(one => Number(one) === s.speed) ?? '1.0'}
          onSelect={value => void control($, '/config', { speed: Number(value) })}
        />,
      ])}
      {SettingsRow(ui, 'mode-row', labels.mode, labelWidth, [
        <Select
          key="reading-mode"
          options={READING_MODES.map(mode => ({ value: mode, label: t(`mode.${mode}`) }))}
          value={readingModeOf(s)}
          onSelect={mode => void control($, '/config', { readingMode: mode })}
        />,
      ])}
      {SettingsRow(ui, 'answer-cue-row', labels.answerCue, labelWidth, [
        <Select
          key="answer-cue"
          options={yesNoOptions()}
          value={s.answerCue === false ? 'no' : 'yes'}
          onSelect={value => void control($, '/config', { answerCue: value === 'yes' })}
        />,
      ])}
      {SettingsRow(ui, 'indicator-row', labels.indicator, labelWidth, [
        <Select
          key="reading-indicator"
          options={READING_INDICATORS.map(kind => ({ value: kind, label: t(`readingIndicator.${kind}`) }))}
          value={READING_INDICATORS.includes(s.readingIndicator as never) ? s.readingIndicator : DEFAULT_READING_INDICATOR}
          onSelect={value => void control($, '/config', { readingIndicator: value })}
        />,
      ])}
      {SettingsRow(ui, 'english-row', labels.english, labelWidth, [
        <Select
          key="english-pronunciation"
          options={yesNoOptions()}
          value={s.englishPronunciation === false ? 'no' : 'yes'}
          onSelect={value => void control($, '/config', { englishPronunciation: value === 'yes' })}
        />,
      ])}
      {SettingsRow(ui, 'path-row', labels.paths, labelWidth, [
        <Select
          key="path-reading"
          options={PATH_READING_MODES.map(mode => ({ value: mode, label: t(`pathReading.${mode}`) }))}
          value={PATH_READING_MODES.includes(s.pathReading as never) ? s.pathReading : DEFAULT_PATH_READING}
          onSelect={value => void control($, '/config', { pathReading: value })}
        />,
      ])}
      {SettingsRow(ui, 'link-row', labels.links, labelWidth, [
        <Select
          key="link-reading"
          options={LINK_READING_MODES.map(mode => ({ value: mode, label: t(`linkReading.${mode}`) }))}
          value={LINK_READING_MODES.includes(s.linkReading as never) ? s.linkReading : DEFAULT_LINK_READING}
          onSelect={value => void control($, '/config', { linkReading: value })}
        />,
      ])}
      {SettingsRow(ui, 'announce-row', labels.announce, labelWidth, [
        <Select
          key="announce-links"
          options={yesNoOptions()}
          value={s.announceLinks === false ? 'no' : 'yes'}
          onSelect={value => void control($, '/config', { announceLinks: value === 'yes' })}
        />,
      ])}
      {SettingsRow(ui, 'memory-row', labels.memory, labelWidth, [
        <Select
          key="memory"
          options={MEMORY_DAYS_OPTIONS.map(days => ({
            value: String(days),
            label: days === 0 ? t('settings.memoryOff') : tPlural('settings.memoryDays', days),
          }))}
          value={String(MEMORY_DAYS_OPTIONS.includes(s.historyDays) ? s.historyDays : 30)}
          onSelect={value => void control($, '/config', { historyDays: Number(value) })}
        />,
      ])}
      {/* Osobny wiersz pod listą pamięci, tak jak „+ Dodaj głos” pod głosem. */}
      {SettingsRow(ui, 'clear-memory-row', '', labelWidth, [
        <Button key="clear-memory" label={t('settings.clearMemory')} onPress={() => void clearMemory($)} />,
      ])}
      {DictationRows(ui, $, s, labelWidth, labels)}
      {ShortcutRows(ui, $, s, labelWidth, labels)}
      {SettingsHeader(ui, 'extras-header', t('settings.groupExtras'))}
      {SettingsRow(ui, 'sounds-row', labels.sounds, labelWidth, [
        <Select
          key="sounds"
          options={[
            { value: SOUNDS_OFF, label: t('settings.soundsOff') },
            ...s.soundPacks.map(pack => ({ value: pack.id, label: soundPackLabel(pack) })),
          ]}
          value={s.soundCues ? s.soundPack : SOUNDS_OFF}
          onSelect={value => pickSounds($, value)}
        />,
      ])}
      {SettingsRow(ui, 'visualizer-row', labels.visualizer, labelWidth, [
        <Select
          key="visualizer"
          options={VISUALIZER_KINDS.map(kind => ({ value: kind, label: t(`visualizer.${kind}`) }))}
          value={VISUALIZER_KINDS.includes(s.visualizer as never) ? s.visualizer : 'wave'}
          onSelect={value => void control($, '/config', { visualizer: value })}
        />,
      ])}
      {hasColor &&
        SettingsRow(ui, 'color-row', labels.color, labelWidth, [
          <Select
            key="visualizer-color"
            options={VISUAL_COLORS.map(color => ({ value: color.id, label: t(`color.${color.id}` as MessageKey) }))}
            value={VISUAL_COLORS.some(color => color.id === s.visualizerColor) ? s.visualizerColor : 'orange'}
            onSelect={value => void control($, '/config', { visualizerColor: value })}
          />,
        ])}
    </Box>
  )
}

// Rysuje panel ustawień dla bieżącego stanu serwera.
export async function renderSettingsPane($: EngineInterface, ui: ElementTable) {
  const { Text } = ui
  await applyUiLanguage($)
  const s = await readStatus($)
  if (s === null) return <Text dimColor>{t('languages.serverDown')}</Text>
  const { version } = await pluginEnv($)
  return SettingsBlock(ui, $, s, version)
}
