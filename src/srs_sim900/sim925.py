from .device import SIMDevice


class SIM925(SIMDevice):
    """SRS SIM925 High-Resolution Voltage Source.

    Ultra-stable, high-resolution DC voltage source.  Similar to the SIM928
    but with higher resolution DAC and typically lower noise floor.

    Live readouts (updated every iteration):
        output_level   float | None  — actual output voltage (V), OLVL?
        output_enabled bool  | None  — output on/off state, OPEN?
        setpoint       float | None  — voltage setpoint, VOLT?

    Queued writes:
        set_voltage(v)   — VOLT <v>
        set_output(bool) — OPON / OPOF

    NOTE: Command mnemonics should be verified against the SRS SIM925
          manual §3 before use on hardware.

    Reference: SRS SIM925 manual, §3 (Remote Operation).
    """

    def __init__(self, name: str, port: int, con):
        super().__init__(name, port, con)
        self.output_level:   float | None = None
        self.output_enabled: bool  | None = None
        self.setpoint:       float | None = None
        self._cmds: list[str] = []

    def perform_iteration(self):
        with self._slot():
            try:
                self.output_level = float(self._q('OLVL?'))
            except ValueError:
                self.output_level = None
            try:
                resp = self._q('OPEN?').strip()
                self.output_enabled = resp in ('1', 'ON')
            except Exception:
                self.output_enabled = None
            try:
                self.setpoint = float(self._q('VOLT?'))
            except ValueError:
                self.setpoint = None
            cmds, self._cmds = self._cmds, []
            for cmd in cmds:
                self._w(cmd)

    def set_voltage(self, volts: float):
        """Queue a voltage setpoint change: VOLT <v>."""
        self._cmds.append(f'VOLT {volts:.8f}')

    def set_output(self, on: bool):
        """Queue output enable (OPON) or disable (OPOF)."""
        self._cmds.append('OPON' if on else 'OPOF')
