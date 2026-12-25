from .device import SIMDevice


class SIM928(SIMDevice):
    """SRS SIM928 Isolated Voltage Source (±20 V).

    Commonly used to drive laser piezo actuators or bias inputs.

    Live readouts (updated every iteration):
        output_level   float       — actual output voltage (V), OLVL?
        output_enabled bool|None   — output on/off, OPEN?
        setpoint       float|None  — voltage setpoint, VOLT?

    Queued writes:
        set_voltage(v)   — VOLT <v>
        set_output(bool) — OPON / OPOF

    Reference: SRS SIM928 manual, §3 (Remote Operation).
    """

    def __init__(self, name: str, port: int, con):
        super().__init__(name, port, con)
        self.output_level:   float | None = None
        self.output_enabled: bool  | None = None
        self.setpoint:       float | None = None
        self._pending: dict[str, str] = {}

    def perform_iteration(self):
        with self._slot():
            self.output_level   = float(self._q('OLVL?'))
            resp = self._q('OPEN?')
            self.output_enabled = resp.strip() in ('1', 'ON')
            self.setpoint       = float(self._q('VOLT?'))
            for key, val in list(self._pending.items()):
                if key == '_output':
                    self._w(val)            # val is the full command: OPON / OPOF
                else:
                    self._w(f'{key} {val}')
            self._pending.clear()

    def set_voltage(self, volts: float):
        """Queue a voltage setpoint change (−20 to +20 V), VOLT."""
        self._pending['VOLT'] = f'{volts:.6f}'

    def set_output(self, on: bool):
        """Queue output enable (OPON) or disable (OPOF)."""
        self._pending['_output'] = 'OPON' if on else 'OPOF'
