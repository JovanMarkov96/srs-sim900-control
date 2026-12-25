from .device import SIMDevice


class SIM970(SIMDevice):
    """SRS SIM970 Quad Digital Voltmeter (4 independent channels).

    Live readouts (updated every iteration):
        voltage   list[float | None]  — [ch1, ch2, ch3, ch4] in volts

    Reference: SRS SIM970 manual, §3 (Remote Operation).
    """

    N_CHANNELS = 4

    def __init__(self, name: str, port: int, con):
        super().__init__(name, port, con)
        self.voltage: list[float | None] = [None] * self.N_CHANNELS

    def perform_iteration(self):
        with self._slot():
            for ch in range(1, self.N_CHANNELS + 1):
                try:
                    self.voltage[ch - 1] = float(self._q(f'VOLT? {ch}'))
                except ValueError:
                    self.voltage[ch - 1] = None

    def get_channel(self, ch: int) -> float | None:
        """Return the most-recently measured voltage on channel *ch* (1-based)."""
        if not 1 <= ch <= self.N_CHANNELS:
            raise ValueError(f'Channel must be 1–{self.N_CHANNELS}')
        return self.voltage[ch - 1]
