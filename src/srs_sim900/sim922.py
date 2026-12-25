from .device import SIMDevice


class SIM922(SIMDevice):
    """SRS SIM922 Diode Temperature Monitor (4-channel).

    Reads diode-based temperature sensors (e.g. DT-670, DT-471) using
    user-selectable NIST calibration curves.

    Live readouts (updated every iteration):
        temperature   list[float | None]  — [ch1, ch2, ch3, ch4] in Kelvin

    Queued writes:
        set_curve(ch, curve_id)  — CURV <ch>,<id>  (see manual §3 for curve list)
        set_excitation(on)       — EXON / EXOF

    Reference: SRS SIM922 manual, §3 (Remote Operation).
    """

    N_CHANNELS = 4

    def __init__(self, name: str, port: int, con):
        super().__init__(name, port, con)
        self.temperature: list[float | None] = [None] * self.N_CHANNELS
        self._cmds: list[str] = []

    def perform_iteration(self):
        with self._slot():
            for ch in range(1, self.N_CHANNELS + 1):
                try:
                    self.temperature[ch - 1] = float(self._q(f'TVAL? {ch}'))
                except ValueError:
                    self.temperature[ch - 1] = None
            cmds, self._cmds = self._cmds, []
            for cmd in cmds:
                self._w(cmd)

    def get_channel(self, ch: int) -> float | None:
        """Return the most-recently read temperature on channel *ch* (1-based, Kelvin)."""
        if not 1 <= ch <= self.N_CHANNELS:
            raise ValueError(f'Channel must be 1–{self.N_CHANNELS}')
        return self.temperature[ch - 1]

    def set_curve(self, ch: int, curve_id: int):
        """Queue a calibration curve change for channel *ch*: CURV <ch>,<id>."""
        if not 1 <= ch <= self.N_CHANNELS:
            raise ValueError(f'Channel must be 1–{self.N_CHANNELS}')
        self._cmds.append(f'CURV {ch},{curve_id}')

    def set_excitation(self, on: bool):
        """Queue excitation enable (EXON) or disable (EXOF)."""
        self._cmds.append('EXON' if on else 'EXOF')
