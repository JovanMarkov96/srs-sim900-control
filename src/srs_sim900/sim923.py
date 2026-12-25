from .device import SIMDevice


class SIM923(SIMDevice):
    """SRS SIM923 Platinum RTD Temperature Monitor (4-channel).

    Reads PT-100 or PT-1000 resistive temperature sensors.

    Live readouts (updated every iteration):
        temperature   list[float | None]  — [ch1–ch4] in Kelvin
        resistance    list[float | None]  — [ch1–ch4] raw resistance in Ohms

    Queued writes:
        set_rtd_type(ch, rtd_id)  — STYP <ch>,<id>  (0=PT100, 1=PT1000; see manual)

    Reference: SRS SIM923 manual, §3 (Remote Operation).
    """

    N_CHANNELS = 4

    def __init__(self, name: str, port: int, con):
        super().__init__(name, port, con)
        self.temperature: list[float | None] = [None] * self.N_CHANNELS
        self.resistance:  list[float | None] = [None] * self.N_CHANNELS
        self._cmds: list[str] = []

    def perform_iteration(self):
        with self._slot():
            for ch in range(1, self.N_CHANNELS + 1):
                try:
                    self.temperature[ch - 1] = float(self._q(f'TVAL? {ch}'))
                except ValueError:
                    self.temperature[ch - 1] = None
                try:
                    self.resistance[ch - 1] = float(self._q(f'RVAL? {ch}'))
                except ValueError:
                    self.resistance[ch - 1] = None
            cmds, self._cmds = self._cmds, []
            for cmd in cmds:
                self._w(cmd)

    def get_channel(self, ch: int) -> float | None:
        """Return the most-recently read temperature on channel *ch* (1-based, Kelvin)."""
        if not 1 <= ch <= self.N_CHANNELS:
            raise ValueError(f'Channel must be 1–{self.N_CHANNELS}')
        return self.temperature[ch - 1]

    def set_rtd_type(self, ch: int, rtd_id: int):
        """Queue RTD type selection for channel *ch*: STYP <ch>,<id>."""
        if not 1 <= ch <= self.N_CHANNELS:
            raise ValueError(f'Channel must be 1–{self.N_CHANNELS}')
        self._cmds.append(f'STYP {ch},{rtd_id}')
