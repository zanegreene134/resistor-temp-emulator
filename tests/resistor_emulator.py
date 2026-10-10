"""ctypes wrapper around the real C++ in src/."""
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
            ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_int,
        ]

        _lib.c_seriesRheostatResistance.restype = ctypes.c_double
        _lib.c_seriesRheostatResistance.argtypes = [
            ctypes.c_int, ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_int,
        ]

        _lib.c_dualRheostatWiperCodes.restype = None
        _lib.c_dualRheostatWiperCodes.argtypes = [
            ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_int,
            ctypes.c_double, ctypes.c_int,
            ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ]

        _lib.c_dualRheostatResistance.restype = ctypes.c_double
        _lib.c_dualRheostatResistance.argtypes = [
            ctypes.c_int, ctypes.c_int, ctypes.c_double, ctypes.c_double, ctypes.c_int,
            ctypes.c_double, ctypes.c_int,
        ]

        _lib.c_temperatureControllerRun.restype = None
        _lib.c_temperatureControllerRun.argtypes = [
            ctypes.c_double, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ]
    return _lib


def pt100_resistance(temp_c: float) -> float:
    return _lib_handle().c_pt100Resistance(temp_c)


def series_rheostat_wiper_code(target_ohms: float, base_ohms: float,
                                wiper_resistance_ohms: float,
                                pot_full_scale_ohms: float, steps: int) -> int:
    return _lib_handle().c_seriesRheostatWiperCode(
        target_ohms, base_ohms, wiper_resistance_ohms, pot_full_scale_ohms, steps)


def series_rheostat_resistance(wiper_code: int, base_ohms: float,
                                wiper_resistance_ohms: float,
                                pot_full_scale_ohms: float, steps: int) -> float:
    return _lib_handle().c_seriesRheostatResistance(
        wiper_code, base_ohms, wiper_resistance_ohms, pot_full_scale_ohms, steps)


def dual_rheostat_wiper_codes(target_ohms: float, floor_ohms: float,
                               coarse_full_scale_ohms: float, coarse_steps: int,
                               fine_full_scale_ohms: float, fine_steps: int) -> tuple[int, int]:
    coarse_code = ctypes.c_int()
    fine_code = ctypes.c_int()
    _lib_handle().c_dualRheostatWiperCodes(
        target_ohms, floor_ohms, coarse_full_scale_ohms, coarse_steps,
        fine_full_scale_ohms, fine_steps, ctypes.byref(coarse_code), ctypes.byref(fine_code))
    return coarse_code.value, fine_code.value


def dual_rheostat_resistance(coarse_code: int, fine_code: int, floor_ohms: float,
                              coarse_full_scale_ohms: float, coarse_steps: int,
                              fine_full_scale_ohms: float, fine_steps: int) -> float:
    return _lib_handle().c_dualRheostatResistance(
        coarse_code, fine_code, floor_ohms, coarse_full_scale_ohms, coarse_steps,
        fine_full_scale_ohms, fine_steps)


def temperature_controller_run(temp_c: float) -> tuple[int, int]:
    channel = ctypes.c_int()
    code = ctypes.c_int()
    _lib_handle().c_temperatureControllerRun(temp_c, ctypes.byref(channel), ctypes.byref(code))
    return channel.value, code.value
