from .device import SIMDevice


class SIM983(SIMDevice):
    """SRS SIM983 Scaling Amplifier.

    Single-channel amplifier with continuously adjustable gain and DC offset.
    Output = gain × input + offset.

    Live readouts (updated every iteration):
        output   float | None  — live output value (V), ODAT?

    Queued writes:
        set_gain(g)      — GAIN <g>   (continuously variable; see manual for range)
        set_offset(v)    — OFST <v>   (DC offset voltage, V)

    NOTE: Command mnemonics (ODAT, GAIN, OFST) should be verified against
          the SRS SIM983 manual §3 before use on hardware.

    Reference: SRS SIM983 manual, §3 (Remote Operation).
    """

    def __init__(self, name: str, port: int, con):
        super().__init__(name, port, con)
        self.output: float | None = None
        self._cmds: list[str] = []

    def perform_iteration(self):
        with self._slot():
            try:
                self.output = float(self._q('ODAT?'))
            except ValueError:
                self.output = None
            cmds, self._cmds = self._cmds, []
            for cmd in cmds:
                self._w(cmd)

    def set_gain(self, gain: float):
        """Queue a gain change: GAIN <g>."""
        self._cmds.append(f'GAIN {gain:.6f}')

    def set_offset(self, volts: float):
        """Queue a DC offset change (V): OFST <v>."""
        self._cmds.append(f'OFST {volts:.6f}')
