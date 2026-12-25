from .device import SIMDevice


class SIM918(SIMDevice):
    """SRS SIM918 Precision Current Preamplifier (transimpedance amplifier).

    Converts small currents to a voltage output; commonly used with
    photodiodes or electrometer applications.

    Live readouts (updated every iteration):
        current   float | None  — measured input current (A), IMON?

    Queued writes:
        set_sensitivity(rang)  — RANG <n>   (selects A/V sensitivity, see manual)
        set_bias(volts)        — BIAS <v>   (input bias voltage, V)

    NOTE: Command mnemonics (IMON, RANG, BIAS) should be verified against
          the SRS SIM918 manual §3 before use on hardware.

    Reference: SRS SIM918 manual, §3 (Remote Operation).
    """

    def __init__(self, name: str, port: int, con):
        super().__init__(name, port, con)
        self.current: float | None = None
        self._cmds: list[str] = []

    def perform_iteration(self):
        with self._slot():
            try:
                self.current = float(self._q('IMON?'))
            except ValueError:
                self.current = None
            cmds, self._cmds = self._cmds, []
            for cmd in cmds:
                self._w(cmd)

    def set_sensitivity(self, rang: int):
        """Queue a sensitivity range change: RANG <n>."""
        self._cmds.append(f'RANG {rang}')

    def set_bias(self, volts: float):
        """Queue an input bias voltage change (V): BIAS <v>."""
        self._cmds.append(f'BIAS {volts:.6f}')
