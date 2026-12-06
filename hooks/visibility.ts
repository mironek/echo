// Wyjście z czatu w aplikacji: gdy czat, który Echo czyta, znika z ekranu (inny czat, ustawienia, Plugins),
// aplikacja zgłasza odłączenie klienta (session.detach) i czytanie jest od razu pauzowane. Minimalizacja nie
// odłącza klienta, więc czytanie w tle trwa dalej. Serwer pauzuje tylko wtedy, gdy czyta właśnie ten czat.
// Wersja zapasowa (gdyby odłączenie przychodziło też przy czacie na ekranie): commit b3023b0 sprawdza, czy pasek
// Echo się narysował, i pauzuje dopiero, gdy nie.

import type { EngineInterface } from 'claude-code'

import { callServer, isReading, logEvent } from './server'

// Po odłączeniu klienta: pauza czytania tego czatu.
export function pauseOnChatLeft($: EngineInterface): void {
  if (!isReading()) return
  void logEvent($, 'chat left', 'session detached')
  void callServer($, '/leave', {})
}
