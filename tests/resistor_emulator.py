"""ctypes wrapper around the real C++ in src/."""
import ctypes
from types import SimpleNamespace
from pathlib import Path

_lib = None


class _SweepResult(ctypes.Structure):
    _fields_ = [("temp_c", ctypes.c_double), ("ohms", ctypes.c_double),
                ("progress", ctypes.c_double), ("state", ctypes.c_int)]


IDLE, RUNNING, FINISHED = 0, 1, 2


class _RigResult(ctypes.Structure):
    _fields_ = [("ohms", ctypes.c_double), ("nominal", ctypes.c_double),
                ("reachable", ctypes.c_int), ("coarse", ctypes.c_int), ("fine", ctypes.c_int),
                ("i2c_ok", ctypes.c_int)]


def _lib_handle():
    global _lib
    if _lib is None:
        lib_path = Path(__file__).resolve().parent.parent / "build" / "libresistoremulator.dylib"
        _lib = ctypes.CDLL(str(lib_path))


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





        _lib.c_targetOhmsControllerRun.restype = None
        _lib.c_targetOhmsControllerRun.argtypes = [
            ctypes.c_double, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ]

        _lib.c_thermistorProfileCount.restype = ctypes.c_int
        _lib.c_thermistorProfileCount.argtypes = []

        _lib.c_thermistorProfileName.restype = ctypes.c_char_p
        _lib.c_thermistorProfileName.argtypes = [ctypes.c_int]

        _lib.c_thermistorResistance.restype = ctypes.c_double
        _lib.c_thermistorResistance.argtypes = [ctypes.c_int, ctypes.c_double]

        _lib.c_thermistorTempAtResistance.restype = ctypes.c_double
        _lib.c_thermistorTempAtResistance.argtypes = [ctypes.c_int, ctypes.c_double]

        _lib.c_thermistorTempRange.restype = ctypes.c_int
        _lib.c_thermistorTempRange.argtypes = [
            ctypes.c_int, ctypes.c_double, ctypes.c_double,
            ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double),
        ]

        _lib.c_calNew.restype = ctypes.c_void_p
        _lib.c_calNew.argtypes = []
        _lib.c_calFree.restype = None
        _lib.c_calFree.argtypes = [ctypes.c_void_p]
        _lib.c_calReset.restype = None
        _lib.c_calReset.argtypes = [ctypes.c_void_p]
        _lib.c_calRequestFor.restype = ctypes.c_double
        _lib.c_calRequestFor.argtypes = [ctypes.c_void_p, ctypes.c_double]
        _lib.c_calRecord.restype = ctypes.c_int
        _lib.c_calRecord.argtypes = [ctypes.c_void_p, ctypes.c_double, ctypes.c_double]
        _lib.c_calPointCount.restype = ctypes.c_int
        _lib.c_calPointCount.argtypes = [ctypes.c_void_p]
        _lib.c_calFloorOhms.restype = ctypes.c_double
        _lib.c_calFloorOhms.argtypes = [ctypes.c_void_p]
        _lib.c_calCeilingOhms.restype = ctypes.c_double
        _lib.c_calCeilingOhms.argtypes = [ctypes.c_void_p]
        _lib.c_calSerialize.restype = ctypes.c_int
        _lib.c_calSerialize.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
        _lib.c_calLoad.restype = ctypes.c_int
        _lib.c_calLoad.argtypes = [ctypes.c_void_p, ctypes.c_char_p]

        _lib.c_rigNew.restype = ctypes.c_void_p
        _lib.c_rigNew.argtypes = []
        _lib.c_rigFree.restype = None
        _lib.c_rigFree.argtypes = [ctypes.c_void_p]
        _lib.c_rigCalibration.restype = ctypes.c_void_p
        _lib.c_rigCalibration.argtypes = [ctypes.c_void_p]
        _lib.c_rigSetOhms.restype = None
        _lib.c_rigSetOhms.argtypes = [ctypes.c_void_p, ctypes.c_double, ctypes.POINTER(_RigResult)]
        _lib.c_rigSetThermistor.restype = ctypes.c_int
        _lib.c_rigSetThermistor.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.c_double, ctypes.POINTER(_RigResult)]
        _lib.c_rigRecordMeasurement.restype = ctypes.c_int
        _lib.c_rigRecordMeasurement.argtypes = [ctypes.c_void_p, ctypes.c_double]
        _lib.c_rigLastTarget.restype = ctypes.c_int
        _lib.c_rigLastTarget.argtypes = [ctypes.c_void_p, ctypes.POINTER(_RigResult)]

        _lib.c_rigPark.restype = None
        _lib.c_rigPark.argtypes = [ctypes.c_void_p]
        _lib.c_rigHasTarget.restype = ctypes.c_int
        _lib.c_rigHasTarget.argtypes = [ctypes.c_void_p]
        _lib.c_rigMockCodes.restype = None
        _lib.c_rigMockCodes.argtypes = [
            ctypes.c_void_p, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int)]
        _lib.c_rigMockCallCounts.restype = None
        _lib.c_rigMockCallCounts.argtypes = [
            ctypes.c_void_p, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int)]
        _lib.c_rigRunSweep.restype = ctypes.c_int
        _lib.c_rigRunSweep.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.c_double, ctypes.c_double, ctypes.c_double,
            ctypes.c_int, ctypes.c_int, ctypes.c_int,
            ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double),
            ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int)]
        _lib.c_rigFailI2c.restype = None
        _lib.c_rigFailI2c.argtypes = [ctypes.c_void_p, ctypes.c_int]
        _lib.c_rigSetCodes.restype = ctypes.c_int
        _lib.c_rigSetCodes.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.POINTER(_RigResult)]

        _lib.c_sweepNew.restype = ctypes.c_void_p
        _lib.c_sweepNew.argtypes = []
        _lib.c_sweepFree.restype = None
        _lib.c_sweepFree.argtypes = [ctypes.c_void_p]
        _lib.c_sweepStart.restype = ctypes.c_int
        _lib.c_sweepStart.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.c_double, ctypes.c_double, ctypes.c_double,
            ctypes.c_int, ctypes.c_double, ctypes.c_double, ctypes.c_uint32]
        _lib.c_sweepStop.restype = None
        _lib.c_sweepStop.argtypes = [ctypes.c_void_p]
        _lib.c_sweepState.restype = ctypes.c_int
        _lib.c_sweepState.argtypes = [ctypes.c_void_p]
        _lib.c_sweepAt.restype = None
        _lib.c_sweepAt.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(_SweepResult)]
    return _lib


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


def target_ohms_controller_run(target_ohms: float) -> tuple[int, int]:
    coarse = ctypes.c_int()
    fine = ctypes.c_int()
    _lib_handle().c_targetOhmsControllerRun(target_ohms, ctypes.byref(coarse), ctypes.byref(fine))
    return coarse.value, fine.value


def thermistor_profile_count() -> int:
    return _lib_handle().c_thermistorProfileCount()


def thermistor_profile_name(index: int) -> str:
    return _lib_handle().c_thermistorProfileName(index).decode()


def thermistor_resistance(index: int, temp_c: float) -> float:
    return _lib_handle().c_thermistorResistance(index, temp_c)


def thermistor_temp_range(index: int, min_ohms: float, max_ohms: float) -> tuple[bool, float, float]:
    lo = ctypes.c_double()
    hi = ctypes.c_double()
    ok = _lib_handle().c_thermistorTempRange(
        index, min_ohms, max_ohms, ctypes.byref(lo), ctypes.byref(hi))
    return bool(ok), lo.value, hi.value


class Calibration:
    """Handle to the C++ Calibration object."""

    def __init__(self, _borrowed=None):
        self._owned = _borrowed is None
        self._h = _lib_handle().c_calNew() if self._owned else _borrowed

    def __del__(self):
        if getattr(self, "_h", None) and self._owned:
            _lib_handle().c_calFree(self._h)

    def reset(self):
        _lib_handle().c_calReset(self._h)

    def request_for(self, desired_ohms: float) -> float:
        return _lib_handle().c_calRequestFor(self._h, desired_ohms)

    def record(self, nominal_ohms: float, measured_ohms: float) -> bool:
        return bool(_lib_handle().c_calRecord(self._h, nominal_ohms, measured_ohms))

    def point_count(self) -> int:
        return _lib_handle().c_calPointCount(self._h)

    def floor_ohms(self) -> float:
        return _lib_handle().c_calFloorOhms(self._h)

    def ceiling_ohms(self) -> float:
        return _lib_handle().c_calCeilingOhms(self._h)

    def serialize(self) -> str:
        buf = ctypes.create_string_buffer(4096)
        _lib_handle().c_calSerialize(self._h, buf, len(buf))
        return buf.value.decode()

    def load(self, text: str) -> bool:
        return bool(_lib_handle().c_calLoad(self._h, text.encode()))


def _plain(result):
    return SimpleNamespace(
        ohms=result.ohms, nominal=result.nominal, reachable=bool(result.reachable),
        coarse=result.coarse, fine=result.fine, i2c_ok=bool(result.i2c_ok))


class Rig:
    """A TemperatureController wired to two mock digipots."""

    def __init__(self):
        self._h = _lib_handle().c_rigNew()

    def __del__(self):
        if getattr(self, "_h", None):
            _lib_handle().c_rigFree(self._h)

    def calibration(self) -> Calibration:
        return Calibration(_borrowed=_lib_handle().c_rigCalibration(self._h))

    def set_ohms(self, ohms: float) -> SimpleNamespace:
        out = _RigResult()
        _lib_handle().c_rigSetOhms(self._h, ohms, ctypes.byref(out))
        return _plain(out)

    def set_thermistor(self, profile: int, temp_c: float) -> SimpleNamespace:
        out = _RigResult()
        if not _lib_handle().c_rigSetThermistor(self._h, profile, temp_c, ctypes.byref(out)):
            raise ValueError(f"no thermistor profile {profile}")
        return _plain(out)

    def record_measurement(self, measured_ohms: float) -> bool:
        return bool(_lib_handle().c_rigRecordMeasurement(self._h, measured_ohms))

    def last_target(self) -> SimpleNamespace:
        out = _RigResult()
        _lib_handle().c_rigLastTarget(self._h, ctypes.byref(out))
        return _plain(out)

    def park(self):
        _lib_handle().c_rigPark(self._h)

    def has_target(self) -> bool:
        return bool(_lib_handle().c_rigHasTarget(self._h))

    def mock_codes(self) -> tuple[int, int]:
        coarse, fine = ctypes.c_int(), ctypes.c_int()
        _lib_handle().c_rigMockCodes(self._h, ctypes.byref(coarse), ctypes.byref(fine))
        return coarse.value, fine.value

    def run_sweep(self, profile, from_c, to_c, seconds, mode, tick_ms=50) -> list:
        """Run a whole sweep on a simulated clock through the controller. One row per tick:
        time, the sweep's target ohms, the model's ohms for the codes sent, and the codes.
        Empty if the sweep is refused."""
        size = int(seconds * 1000 / tick_ms) + 4
        t = (ctypes.c_double * size)()
        ohms = (ctypes.c_double * size)()
        nominal = (ctypes.c_double * size)()
        coarse = (ctypes.c_int * size)()
        fine = (ctypes.c_int * size)()
        n = _lib_handle().c_rigRunSweep(
            self._h, profile, from_c, to_c, seconds, _MODES.get(mode, -1), tick_ms, size,
            t, ohms, nominal, coarse, fine)
        return [SimpleNamespace(t_ms=int(t[i]), ohms=ohms[i], nominal=nominal[i],
                                coarse=coarse[i], fine=fine[i]) for i in range(n)]

    def mock_call_counts(self) -> tuple[int, int]:
        coarse, fine = ctypes.c_int(), ctypes.c_int()
        _lib_handle().c_rigMockCallCounts(self._h, ctypes.byref(coarse), ctypes.byref(fine))
        return coarse.value, fine.value

    def fail_i2c(self, failing: bool):
        _lib_handle().c_rigFailI2c(self._h, 1 if failing else 0)

    def set_codes(self, coarse: int, fine: int) -> SimpleNamespace:
        out = _RigResult()
        if not _lib_handle().c_rigSetCodes(self._h, coarse, fine, ctypes.byref(out)):
            raise ValueError(f"codes out of range: coarse {coarse}, fine {fine}")
        return _plain(out)


def thermistor_temp_at_resistance(index: int, ohms: float) -> float:
    return _lib_handle().c_thermistorTempAtResistance(index, ohms)


_MODES = {"temperature": 0, "resistance": 1}


class SweepHandle:
    """Handle to the C++ Sweep engine."""

    def __init__(self):
        self._h = _lib_handle().c_sweepNew()

    def __del__(self):
        if getattr(self, "_h", None):
            _lib_handle().c_sweepFree(self._h)

    def start(self, profile, from_c, to_c, seconds, mode, min_ohms, max_ohms, now_ms) -> bool:
        return bool(_lib_handle().c_sweepStart(
            self._h, profile, from_c, to_c, seconds, _MODES.get(mode, -1), min_ohms, max_ohms,
            now_ms & 0xFFFFFFFF))

    def stop(self):
        _lib_handle().c_sweepStop(self._h)

    def state(self) -> int:
        return _lib_handle().c_sweepState(self._h)

    def at(self, now_ms) -> SimpleNamespace:
        out = _SweepResult()
        _lib_handle().c_sweepAt(self._h, now_ms & 0xFFFFFFFF, ctypes.byref(out))
        return SimpleNamespace(temp_c=out.temp_c, ohms=out.ohms, progress=out.progress, state=out.state)
