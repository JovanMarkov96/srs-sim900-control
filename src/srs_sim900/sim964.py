from .device import SIMDevice


class SIM964(SIMDevice):
    """SRS SIM964 Analog Filter.

    Programmable low-pass or high-pass filter module.

    Live readouts (updated every iteration):
        frequency   float | None  — current cutoff frequency (Hz), FREQ?
        filter_type str   | None  — 'LP' or 'HP', FTYP?

    Queued writes:
        set_frequency(hz)      — FREQ <f>
        set_filter_type(typ)   — FTYP LP / FTYP HP

    NOTE: Command mnemonics (FREQ, FTYP) should be verified against
          the SRS SIM964 manual §3 before use on hardware.

    Reference: SRS SIM964 manual, §3 (Remote Operation).
    """

    def __init__(self, name: str, port: int, con):
        super().__init__(name, port, con)
        self.frequency:   float | None = None
        self.filter_type: str   | None = None
        self._cmds: list[str] = []

    def perform_iteration(self):
        with self._slot():
            try:
                self.frequency = float(self._q('FREQ?'))
            except ValueError:
                self.frequency = None
            try:
                self.filter_type = self._q('FTYP?').strip().upper()
            except Exception:
                self.filter_type = None
            cmds, self._cmds = self._cmds, []
            for cmd in cmds:
                self._w(cmd)

    def set_frequency(self, hz: float):
        """Queue a cutoff frequency change (Hz): FREQ <f>."""
        self._cmds.append(f'FREQ {hz:.4f}')

    def set_filter_type(self, typ: str):
        """Queue filter type: 'LP' (low-pass) or 'HP' (high-pass)."""
        typ = typ.upper()
        if typ not in ('LP', 'HP'):
            raise ValueError("Filter type must be 'LP' or 'HP'")
        self._cmds.append(f'FTYP {typ}')


class SIM965(SIM964):
    """SRS SIM965 Analog Filter.

    High-pass filter variant sharing the SIM964 remote command set.
    Reference: SRS SIM965 manual, §3 (Remote Operation).
    """
