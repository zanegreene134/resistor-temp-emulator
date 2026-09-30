"""ctypes wrapper around the real C++ implementation in src/, so the pytest
suite exercises the actual firmware logic rather than a Python
reimplementation of it."""
import ctypes
from pathlib import Path

_lib = None


def _lib_handle():
    global _lib
    if _lib is None:
        lib_path = Path(__file__).resolve().parent.parent / "build" / "libresistoremulator.dylib"
        _lib = ctypes.CDLL(str(lib_path))

        _lib.c_pt100Resistance.restype = ctypes.c_double
        _lib.c_pt100Resistance.argtypes = [ctypes.c_double]

        _lib.c_seriesRheostatWiperCode.restype = ctypes.c_int
        _lib.c_seriesRheostatWiperCode.argtypes = [
            ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_int,
        ]

        _lib.c_seriesRheostatResistance.restype = ctypes.c_double
        _lib.c_seriesRheostatResistance.argtypes = [
            ctypes.c_int, ctypes.c_double, ctypes.c_double, ctypes.c_int,
        ]

        _lib.c_temperatureControllerRun.restype = None
        _lib.c_temperatureControllerRun.argtypes = [
            ctypes.c_double, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ]
    return _lib


def pt100_resistance(temp_c: float) -> float:
    return _lib_handle().c_pt100Resistance(temp_c)


def series_rheostat_wiper_code(target_ohms: float, base_ohms: float,
                                pot_full_scale_ohms: float, steps: int) -> int:
    return _lib_handle().c_seriesRheostatWiperCode(
        target_ohms, base_ohms, pot_full_scale_ohms, steps)


def series_rheostat_resistance(wiper_code: int, base_ohms: float,
                                pot_full_scale_ohms: float, steps: int) -> float:
    return _lib_handle().c_seriesRheostatResistance(
        wiper_code, base_ohms, pot_full_scale_ohms, steps)


def temperature_controller_run(temp_c: float) -> tuple[int, int]:
    channel = ctypes.c_int()
    code = ctypes.c_int()
    _lib_handle().c_temperatureControllerRun(temp_c, ctypes.byref(channel), ctypes.byref(code))
    return channel.value, code.value
