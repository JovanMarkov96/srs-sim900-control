from .device import SIMDevice


class SIM921(SIMDevice):
    """SRS SIM921 AC Resistance Bridge.

    High-precision resistance measurement via AC excitation; used for
    cryogenic thermometry with resistive sensors (NTD Ge, RuO2, etc.).

    Live readouts (updated every iteration):
        resistance   float | None  — measured resistance (Ω), RVAL?
        phase        float | None  — phase angle (degrees), PHAS?

    Queued writes:
        set_frequency(hz)     — FREQ <f>   (AC excitation frequency, Hz)
        set_range(rang)       — RANG <n>   (resistance range; see manual)
        set_excitation(level) — EXCI <n>   (excitation current level; see manual)

    NOTE: Command mnemonics should be verified against the SRS SIM921
          manual §3 before use on hardware.

    Reference: SRS SIM921 manual, §3 (Remote Operation).
    """

    def __init__(self, name: str, port: int, con):
        super().__init__(name, port, con)
        self.resistance: float | None = None
        self.phase:      float | None = None
        self._cmds: list[str] = []

    def perform_iteration(self):
        with self._slot():
            try:
                self.resistance = float(self._q('RVAL?'))
            except ValueError:
                self.resistance = None
            try:
                self.phase = float(self._q('PHAS?'))
            except ValueError:
                self.phase = None
            cmds, self._cmds = self._cmds, []
            for cmd in cmds:
                self._w(cmd)

    def set_frequency(self, hz: float):
        """Queue excitation frequency change (Hz): FREQ <f>."""
        self._cmds.append(f'FREQ {hz:.3f}')

    def set_range(self, rang: int):
        """Queue resistance range selection: RANG <n>."""
        self._cmds.append(f'RANG {rang}')

    def set_excitation(self, level: int):
        """Queue excitation current level: EXCI <n>."""
        self._cmds.append(f'EXCI {level}')
