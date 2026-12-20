import ctypes
from contextlib import contextmanager
from hashlib import sha256


@contextmanager
def single_instance(folder):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateMutexW
    create.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
    create.restype = ctypes.c_void_p
    key = sha256(str(folder.resolve()).casefold().encode()).hexdigest()
    handle = create(None, False, "Global\\Safinah-" + key)
    error = ctypes.get_last_error()
    if not handle:
        raise OSError("No se pudo bloquear el inventario")
    try:
        yield error != 183
    finally:
        kernel.CloseHandle(ctypes.c_void_p(handle))
