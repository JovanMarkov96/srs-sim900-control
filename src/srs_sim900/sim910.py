from .device import SIMDevice


class SIM910(SIMDevice):
    """SRS SIM910 JFET Preamplifier.

    Low-noise voltage preamplifier with selectable gain, coupling, and polarity.

    Live readouts (updated every iteration):
        gain     int  | None  — current gain setting (1, 10, or 100), GAIN?
        dc_coupled bool | None — True = DC, False = AC, DCCP?
        inverted   bool | None — True = inverted output, INVT?

    Queued writes:
        set_gain(g)          — GAIN <g>   (1 / 10 / 100)
        set_dc_coupled(bool) — DCCP 1 / DCCP 0
        set_inverted(bool)   — INVT 1 / INVT 0

    Reference: SRS SIM910 manual, §3 (Remote Operation).
    """

    VALID_GAINS = {1, 10, 100}

    def __init__(self, name: str, port: int, con):
        super().__init__(name, port, con)
        self.gain:       int  | None = None
        self.dc_coupled: bool | None = None
        self.inverted:   bool | None = None
        self._cmds: list[str] = []

    def perform_iteration(self):
        with self._slot():
            try:
                self.gain = int(float(self._q('GAIN?')))
            except ValueError:
                self.gain = None
            try:
                self.dc_coupled = self._q('DCCP?').strip() in ('1', 'ON')
            except Exception:
                self.dc_coupled = None
            try:
                self.inverted = self._q('INVT?').strip() in ('1', 'ON')
            except Exception:
                self.inverted = None
            cmds, self._cmds = self._cmds, []
            for cmd in cmds:
                self._w(cmd)

    def set_gain(self, g: int):
        """Queue a gain change (1, 10, or 100): GAIN <g>."""
        if g not in self.VALID_GAINS:
            raise ValueError(f'Gain must be one of {self.VALID_GAINS}')
        self._cmds.append(f'GAIN {g}')

    def set_dc_coupled(self, dc: bool):
        """Queue coupling change: DCCP 1 (DC) or DCCP 0 (AC)."""
        self._cmds.append(f'DCCP {"1" if dc else "0"}')

    def set_inverted(self, invert: bool):
        """Queue polarity change: INVT 1 (inverted) or INVT 0 (normal)."""
        self._cmds.append(f'INVT {"1" if invert else "0"}')


class SIM911(SIM910):
    """SRS SIM911 BJT Preamplifier.

    Same remote command set as the SIM910; distinguished only by model number.
    Reference: SRS SIM911 manual, §3 (Remote Operation).
    """
