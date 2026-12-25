from .device import SIMDevice


class SIM960(SIMDevice):
    """SRS SIM960 Analog PID Controller.

    Live readouts (updated every iteration):
        measure   float  — input signal (V), MMON?
        output    float  — output signal (V), OMON?

    Queued writes (thread-safe: set value + arm flag, picked up next iteration):
        set_setpoint(v)           — SETP
        set_gain(p, i, d)         — GAIN / INTG / DERV
        set_output_offset(v)      — OFST
        set_manual_output(v)      — MOUT
        set_pid_enabled(bool)     — AMAN (1 = auto/PID, 0 = manual)
        enable_p/i/d/offset(bool) — PCTL / ICTL / DCTL / OCTL

    Reference: SRS SIM960 manual, §3 (Remote Operation).
    """

    def __init__(self, name: str, port: int, con):
        super().__init__(name, port, con)
        # Live state (updated by background thread)
        self.measure: float | None = None
        self.output:  float | None = None
        # Pending set commands: {scpi_cmd: value_str}
        self._pending: dict[str, str] = {}

    # ------------------------------------------------------------------
    # Background poll
    # ------------------------------------------------------------------

    def perform_iteration(self):
        with self._slot():
            self.measure = float(self._q('MMON?'))
            self.output  = float(self._q('OMON?'))
            for cmd, val in list(self._pending.items()):
                self._w(f'{cmd} {val}')
            self._pending.clear()

    # ------------------------------------------------------------------
    # Public API (call from any thread)
    # ------------------------------------------------------------------

    def set_setpoint(self, value: float):
        """Set the PID setpoint (V)."""
        self._pending['SETP'] = f'{value:.6f}'

    def set_gain(self, p: float = None, i: float = None, d: float = None):
        """Set proportional (GAIN), integral (INTG), and/or derivative (DERV) gains."""
        if p is not None:
            self._pending['GAIN'] = f'{p:.6f}'
        if i is not None:
            self._pending['INTG'] = f'{i:.6f}'
        if d is not None:
            self._pending['DERV'] = f'{d:.6f}'

    def set_output_offset(self, value: float):
        """Set the additive output offset (V), OFST."""
        self._pending['OFST'] = f'{value:.6f}'

    def set_manual_output(self, value: float):
        """Set the manual output level (V) used when PID is disabled, MOUT."""
        self._pending['MOUT'] = f'{value:.6f}'

    def set_pid_enabled(self, enabled: bool):
        """Switch between PID (AMAN 1) and manual output (AMAN 0)."""
        self._pending['AMAN'] = '1' if enabled else '0'

    def enable_p(self, on: bool):
        self._pending['PCTL'] = '1' if on else '0'

    def enable_i(self, on: bool):
        self._pending['ICTL'] = '1' if on else '0'

    def enable_d(self, on: bool):
        self._pending['DCTL'] = '1' if on else '0'

    def enable_offset(self, on: bool):
        self._pending['OCTL'] = '1' if on else '0'
