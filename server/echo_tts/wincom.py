"""Wspólne narzędzia Windows dla wykrywania i sterowania dyktowaniem: COM przez ctypes, procesy, okna.

Bez dodatkowych pakietów. Moduł importujemy tylko na Windows (os.name == "nt").
"""
import ctypes
import os
import uuid
from ctypes import wintypes

ole32 = ctypes.OleDLL("ole32")
oleaut32 = ctypes.WinDLL("oleaut32")
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32 = ctypes.WinDLL("user32", use_last_error=True)

CLSCTX_ALL = 23
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
# Numery metod IUnknown w tablicy wirtualnej (pozostałe interfejsy zaczynają się od 3).
QUERY_INTERFACE, RELEASE = 0, 2

# region COM


class Guid(ctypes.Structure):
    """Struktura GUID w układzie Windows."""

    _fields_ = [("data", ctypes.c_ubyte * 16)]


def makeGuid(text):
    """Zamienia zapis tekstowy GUID na strukturę dla COM."""
    guid = Guid()
    ctypes.memmove(ctypes.byref(guid), uuid.UUID(text).bytes_le, 16)
    return guid


def callMethod(pointer, index, argTypes, *args):
    """Woła metodę COM o danym numerze; zwraca HRESULT (0 = sukces)."""
    table = ctypes.cast(pointer, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    method = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *argTypes)(table[index])
    return method(pointer, *args)


def release(pointer):
    """Zwalnia obiekt COM (bezpieczne dla pustego wskaźnika)."""
    if pointer:
        callMethod(pointer, RELEASE, ())


def getObject(pointer, index, argTypes, *args):
    """Woła metodę zwracającą obiekt COM w ostatnim argumencie; zwraca wskaźnik albo None."""
    result = ctypes.c_void_p()
    if callMethod(pointer, index, tuple(argTypes) + (ctypes.POINTER(ctypes.c_void_p),), *args, ctypes.byref(result)) != 0:
        return None
    return result.value


def getUint(pointer, index, *args):
    """Woła metodę zwracającą liczbę w ostatnim argumencie; zwraca ją albo None."""
    result = ctypes.c_uint()
    argTypes = (ctypes.c_uint,) * len(args) + (ctypes.POINTER(ctypes.c_uint),)
    if callMethod(pointer, index, argTypes, *args, ctypes.byref(result)) != 0:
        return None
    return result.value


def queryInterface(pointer, iid):
    """Zwraca wskaźnik do innego interfejsu tego samego obiektu albo None."""
    return getObject(pointer, QUERY_INTERFACE, (ctypes.POINTER(Guid),), ctypes.byref(iid))


def createInstance(clsid, iid):
    """Tworzy obiekt COM; zwraca wskaźnik do interfejsu albo None."""
    result = ctypes.c_void_p()
    try:
        ole32.CoCreateInstance(ctypes.byref(clsid), None, CLSCTX_ALL, ctypes.byref(iid), ctypes.byref(result))
    except OSError:
        return None
    return result.value


def initCom():
    """Inicjuje COM w bieżącym wątku (wielowątkowo); kolejne wywołania nic nie psują."""
    try:
        ole32.CoInitializeEx(None, 0)
    except OSError:
        pass


# endregion

# region Procesy i okna

kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
kernel32.QueryFullProcessImageNameW.argtypes = (wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD))
kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
user32.GetAncestor.restype = wintypes.HWND
user32.GetAncestor.argtypes = (wintypes.HWND, wintypes.UINT)
user32.WindowFromPoint.restype = wintypes.HWND
user32.WindowFromPoint.argtypes = (wintypes.POINT,)
user32.ScreenToClient.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.POINT))
user32.PostMessageW.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
user32.IsWindow.argtypes = (wintypes.HWND,)
GA_ROOT = 2


def processFileName(processId):
    """Zwraca małymi literami nazwę pliku programu procesu albo pusty tekst."""
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, processId)
    if not handle:
        return ""
    try:
        buffer = ctypes.create_unicode_buffer(1024)
        size = wintypes.DWORD(len(buffer))
        if not kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return ""
        return os.path.basename(buffer.value).lower()
    finally:
        kernel32.CloseHandle(handle)


def windowProcessId(hwnd):
    """Identyfikator procesu, do którego należy okno (0, gdy okna nie ma)."""
    processId = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(processId))
    return processId.value


class ProcessNames:
    """Pamięć nazw plików procesów (identyfikatory procesów rzadko wracają szybko)."""

    def __init__(self):
        """Pusta pamięć."""
        self.names = {}

    def get(self, processId):
        """Nazwa pliku programu procesu, z pamięci albo odczytana."""
        if processId not in self.names:
            if len(self.names) > 256:
                self.names.clear()
            self.names[processId] = processFileName(processId)
        return self.names[processId]


# endregion
