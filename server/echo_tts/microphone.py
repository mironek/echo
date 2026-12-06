"""Wykrywanie dyktowania: czy aplikacja Claude nagrywa teraz z mikrofonu (tylko Windows).

Dyktowanie w aplikacji Claude słyszy też głos Echo, więc w trakcie nagrywania czytanie jest wstrzymywane.
Mody nie dostają zdarzenia o dyktowaniu, dlatego serwer pyta system dźwięku Windows (WASAPI) o aktywne
sesje nagrywania i o procesy, do których należą. Bez dodatkowych pakietów: COM wołany przez ctypes.
"""
import os
import threading
import time

# Co ile sekund sprawdzać mikrofon.
POLL_INTERVAL_SECONDS = 0.3
# Po błędzie COM kolejna próba dopiero po tylu sekundach.
ERROR_RETRY_SECONDS = 30
# Nazwy plików procesów, których nagrywanie wstrzymuje czytanie (aplikacja desktop i CLI z trybem głosowym).
RECORDING_PROCESS_NAMES = ("claude.exe",)

if os.name == "nt":
    import ctypes

    from .wincom import CLSCTX_ALL, Guid, ProcessNames, createInstance, getObject, getUint, initCom, makeGuid, queryInterface, release

    CLSID_MM_DEVICE_ENUMERATOR = makeGuid("BCDE0395-E52F-467C-8E3D-C4579291692E")
    IID_MM_DEVICE_ENUMERATOR = makeGuid("A95664D2-9614-4F35-A746-DE8DB63617E6")
    IID_AUDIO_SESSION_MANAGER2 = makeGuid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F")
    IID_AUDIO_SESSION_CONTROL2 = makeGuid("BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D")
    E_CAPTURE = 1
    DEVICE_STATE_ACTIVE = 1
    AUDIO_SESSION_STATE_ACTIVE = 1

    # Numery metod w tablicach wirtualnych interfejsów.
    ENUM_AUDIO_ENDPOINTS = 3  # IMMDeviceEnumerator
    COLLECTION_GET_COUNT, COLLECTION_ITEM = 3, 4  # IMMDeviceCollection
    DEVICE_ACTIVATE = 3  # IMMDevice
    GET_SESSION_ENUMERATOR = 5  # IAudioSessionManager2
    SESSIONS_GET_COUNT, SESSIONS_GET_SESSION = 3, 4  # IAudioSessionEnumerator
    SESSION_GET_STATE = 3  # IAudioSessionControl
    SESSION_GET_PROCESS_ID = 14  # IAudioSessionControl2

    # region Sesje nagrywania

    def sessionProcessIds(manager):
        """Zwraca identyfikatory procesów z aktywnymi sesjami nagrywania jednego mikrofonu."""
        processIds = []
        sessions = getObject(manager, GET_SESSION_ENUMERATOR, ())
        if not sessions:
            return processIds
        try:
            for sessionIndex in range(getUint(sessions, SESSIONS_GET_COUNT) or 0):
                control = getObject(sessions, SESSIONS_GET_SESSION, (ctypes.c_int,), sessionIndex)
                if not control:
                    continue
                control2 = queryInterface(control, IID_AUDIO_SESSION_CONTROL2)
                release(control)
                if not control2:
                    continue
                if getUint(control2, SESSION_GET_STATE) == AUDIO_SESSION_STATE_ACTIVE:
                    processId = getUint(control2, SESSION_GET_PROCESS_ID)
                    if processId:
                        processIds.append(processId)
                release(control2)
        finally:
            release(sessions)
        return processIds

    def recordingProcessIds(enumerator):
        """Zwraca identyfikatory procesów, które nagrywają teraz z dowolnego mikrofonu."""
        processIds = []
        devices = getObject(enumerator, ENUM_AUDIO_ENDPOINTS, (ctypes.c_int, ctypes.c_uint), E_CAPTURE, DEVICE_STATE_ACTIVE)
        if not devices:
            return processIds
        try:
            for deviceIndex in range(getUint(devices, COLLECTION_GET_COUNT) or 0):
                device = getObject(devices, COLLECTION_ITEM, (ctypes.c_uint,), deviceIndex)
                if not device:
                    continue
                manager = getObject(
                    device, DEVICE_ACTIVATE, (ctypes.POINTER(Guid), ctypes.c_uint, ctypes.c_void_p),
                    ctypes.byref(IID_AUDIO_SESSION_MANAGER2), CLSCTX_ALL, None,
                )
                release(device)
                if manager:
                    processIds.extend(sessionProcessIds(manager))
                    release(manager)
        finally:
            release(devices)
        return processIds

    # endregion


class DictationWatcher:
    """Wątek sprawdzający mikrofon; dopóki Claude nagrywa, wstrzymuje czytanie."""

    def __init__(self, onRecording, log):
        """onRecording() jest wołane przy każdym sprawdzeniu, w którym Claude nagrywa; log(tekst) zapisuje zdarzenia."""
        self.onRecording = onRecording
        self.log = log
        # Czy Claude nagrywa (stan z ostatniego sprawdzenia; czyta go też dyktowanie z klawisza).
        self.isRecording = False

    def start(self):
        """Uruchamia sprawdzanie w tle (poza Windows nic nie robi)."""
        if os.name == "nt":
            threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        """Pętla wątku: inicjuje COM i co chwilę sprawdza, kto nagrywa."""
        initCom()
        processNames = ProcessNames()
        enumerator = None
        while True:
            try:
                if not enumerator:
                    enumerator = createInstance(CLSID_MM_DEVICE_ENUMERATOR, IID_MM_DEVICE_ENUMERATOR)
                processIds = recordingProcessIds(enumerator) if enumerator else []
                self.check(any(processNames.get(processId) in RECORDING_PROCESS_NAMES for processId in processIds))
                time.sleep(POLL_INTERVAL_SECONDS)
            except Exception as error:
                self.log(f"MIC      check failed: {error}")
                release(enumerator)
                enumerator = None
                time.sleep(ERROR_RETRY_SECONDS)

    def check(self, isRecording):
        """Zapisuje zmianę stanu w logu i wstrzymuje czytanie, dopóki Claude nagrywa."""
        if isRecording != self.isRecording:
            self.isRecording = isRecording
            self.log("MIC      Claude dictation " + ("started" if isRecording else "ended"))
        if isRecording:
            self.onRecording()
