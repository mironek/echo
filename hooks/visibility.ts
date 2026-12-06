// Wykrywanie wyjścia z czatu w aplikacji: gdy czat, który Echo czyta, znika z ekranu (inny czat, ustawienia,
// Plugins), czytanie jest pauzowane. Aplikacja zgłasza wtedy odłączenie klienta (session.detach), ale przy
// przełączaniu czatów zgłasza je także przy powrocie, więc samo zdarzenie nie wystarczy: mod prosi o przerysowanie
// paska Echo i sprawdza, czy aplikacja go narysowała. Czat na ekranie rysuje pasek od razu, czat w tle - wcale.

import type { EngineInterface } from 'claude-code'

import { CHAT_LEFT_CHECK_MS } from './config'
import { callServer, isReading, logEvent } from './server'

// TEST: true = pauza od razu po session.detach (bez czekania na rysowanie paska).
const INSTANT_LEAVE_TEST = false

// Kiedy aplikacja ostatnio rysowała pasek Echo tego czatu.
let lastBarDrawn = 0
// Kiedy mod poprosił o przerysowanie przy sprawdzaniu (0 = nic nie czeka); do pomiaru czasu w logu.
let checkAskedAt = 0

// Zapisuje, że pasek właśnie został narysowany (woła to rysowanie paska); przy sprawdzaniu zapisuje czas w logu.
export function noteBarDrawn($: EngineInterface): void {
  lastBarDrawn = Date.now()
  if (checkAskedAt === 0) return
  void logEvent($, 'chat check', `bar drawn after ${lastBarDrawn - checkAskedAt} ms`)
  checkAskedAt = 0
}

// Po odłączeniu klienta: prosi o przerysowanie paska i - gdy aplikacja go nie narysuje - pauzuje czytanie tego czatu.
export function checkChatLeft($: EngineInterface): void {
  if (!isReading()) return
  // TEST: pauza od razu po odłączeniu, bez sprawdzania paska.
  if (INSTANT_LEAVE_TEST) {
    void logEvent($, 'chat left', 'instant test (detach)')
    void callServer($, '/leave', {})
    return
  }
  const askedAt = Date.now()
  checkAskedAt = askedAt
  $.ui.invalidate('ui.render')
  $.clock.after(CHAT_LEFT_CHECK_MS, async () => {
    if (checkAskedAt === askedAt) checkAskedAt = 0
    if (lastBarDrawn >= askedAt || !isReading()) return
    await logEvent($, 'chat left', `bar not drawn for ${Date.now() - askedAt} ms`)
    await callServer($, '/leave', {})
  })
}
