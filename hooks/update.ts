// Ręczna aktualizacja Echo: odświeża marketplace i aktualizuje wtyczkę przez CLI `claude` (to samo co
// `claude plugin marketplace update` + `claude plugin update`), bo aplikacja desktopowa nie ma przycisku
// odświeżenia marketplace'u, a auto-update jest dla marketplace'ów spoza Anthropic domyślnie wyłączony.

import type { EngineInterface } from 'claude-code'

import { UPDATE_TIMEOUT_MS } from './config'
import { t } from './i18n'
import { pluginEnv } from './setup'

// Wynik aktualizacji: rodzaj i tekst do pokazania użytkownikowi.
export type UpdateResult = { kind: 'updated' | 'upToDate' | 'busy' | 'notInstalled' | 'failed'; message: string }

// Trwa aktualizacja (drugie naciśnięcie przycisku w tym czasie nic nie uruchamia).
let isUpdating = false

// Nazwa marketplace'u z folderu wtyczki: zainstalowane wtyczki leżą w .../plugins/cache/<marketplace>/<wtyczka>/<wersja>.
// null, gdy Echo nie jest zainstalowane z marketplace'u (np. uruchomione z folderu przez --plugin-dir).
function marketplaceOf(root: string): string | null {
  const match = /\/plugins\/cache\/([^/]+)\/[^/]+\/[^/]+$/.exec(root)
  return match?.[1] ?? null
}

// Polecenia do wpisania ręcznie, gdy aktualizacja z poziomu Echo się nie uda.
function manualCommands(pluginId: string, marketplace: string): string {
  return `claude plugin marketplace update ${marketplace}\nclaude plugin update ${pluginId}`
}

// Ścieżka programu Claude Code, w którym działa ta sesja (CLAUDE_PID z hookEnv). Aplikacja desktopowa ma własny
// claude.exe poza PATH, więc tylko tak da się go znaleźć. null, gdy proces to nie `claude` (np. node z npm).
async function runningClaudePath($: EngineInterface, isWindows: boolean): Promise<string | null> {
  const variables: Record<string, string> = await $.process.hookEnv().catch(() => ({}))
  const pid = variables.CLAUDE_PID
  if (!pid || !/^\d+$/.test(pid)) return null
  const lookups = isWindows
    ? [['powershell', '-NoProfile', '-NonInteractive', '-Command', `(Get-Process -Id ${pid}).Path`]]
    : [['readlink', `/proc/${pid}/exe`], ['ps', '-o', 'comm=', '-p', pid]]
  for (const lookup of lookups) {
    try {
      const result = await $.process.run(lookup)
      const path = result.stdout.trim()
      if (result.exitCode === 0 && /[\\/]claude(\.exe)?$/i.test(path)) return path
    } catch {
      // Sposób niedostępny na tym systemie - następny.
    }
  }
  return null
}

// Uruchamia `claude` z argumentami: najpierw program bieżącej sesji, potem `claude` z PATH; na Windows także
// przez cmd (instalacja z npm to claude.cmd, którego nie da się uruchomić bez powłoki). null, gdy nic nie działa.
async function runClaude(
  $: EngineInterface,
  isWindows: boolean,
  args: string[],
): Promise<{ exitCode: number; output: string } | null> {
  const running = await runningClaudePath($, isWindows)
  const fromPath = isWindows ? [['claude'], ['cmd', '/d', '/c', 'claude']] : [['claude']]
  const candidates = running ? [[running], ...fromPath] : fromPath
  for (const command of candidates) {
    try {
      const result = await $.process.run([...command, ...args], { timeoutMs: UPDATE_TIMEOUT_MS })
      // cmd zwraca 9009, gdy nie znajdzie programu - wtedy próbujemy dalej.
      if (result.exitCode === 9009) continue
      return { exitCode: result.exitCode ?? 1, output: `${result.stdout}\n${result.stderr}`.trim() }
    } catch {
      // Program się nie uruchomił - następny kandydat.
    }
  }
  return null
}

// Ostatnia niepusta linia wyniku (krótki opis błędu).
function lastLine(text: string): string {
  return text.trim().split(/\r?\n/).pop() ?? ''
}

// Odświeża marketplace Echo i aktualizuje wtyczkę do najnowszej wersji.
export async function updateEcho($: EngineInterface): Promise<UpdateResult> {
  if (isUpdating) return { kind: 'busy', message: t('update.busy') }
  isUpdating = true
  try {
    const env = await pluginEnv($)
    const marketplace = marketplaceOf(env.root)
    if (!marketplace) return { kind: 'notInstalled', message: t('update.notInstalled') }
    const pluginId = `${$.plugin.name}@${marketplace}`
    const manual = manualCommands(pluginId, marketplace)

    const refreshed = await runClaude($, env.isWindows, ['plugin', 'marketplace', 'update', marketplace])
    if (refreshed === null) return { kind: 'failed', message: t('update.noCli', { commands: manual }) }
    if (refreshed.exitCode !== 0) {
      return { kind: 'failed', message: t('update.failed', { detail: lastLine(refreshed.output), commands: manual }) }
    }

    const updated = await runClaude($, env.isWindows, ['plugin', 'update', pluginId])
    if (updated === null || updated.exitCode !== 0) {
      return { kind: 'failed', message: t('update.failed', { detail: lastLine(updated?.output ?? ''), commands: manual }) }
    }
    // CLI pisze „already at the latest version”, gdy nie ma nic nowszego.
    if (/already at the latest/i.test(updated.output)) {
      return { kind: 'upToDate', message: t('update.upToDate', { version: env.version }) }
    }
    return { kind: 'updated', message: t('update.updated') }
  } finally {
    isUpdating = false
  }
}

// Aktualizacja z przycisku: komunikat na starcie i wynik jako toast.
export async function updateEchoFromButton($: EngineInterface): Promise<void> {
  $.ui.toast(t('update.checking'))
  const result = await updateEcho($)
  $.ui.toast(result.message)
}
