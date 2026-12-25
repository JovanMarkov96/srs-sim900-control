from .device import SIMDevice


class SIM940(SIMDevice):
    """SRS SIM940 10 MHz Rubidium Frequency Standard.

    Provides a disciplined 10 MHz timebase output.  Can also serve as the
    SIM900 external clock reference via the rear-panel TIMEBASE IN connector.

    Live readouts (updated every iteration):
        locked         bool  | None  — True if Rb oscillator is locked, LOCK?
        frequency_err  float | None  — frequency error / correction (Hz), FERR?
        cell_temp      float | None  — Rb cell temperature (°C), CTEM?
        signal_level   float | None  — lamp signal level (arb.), LSIG?

    NOTE: Command mnemonics (LOCK, FERR, CTEM, LSIG) should be verified
          against the SRS SIM940 manual §3 before use on hardware.

    Reference: SRS SIM940 manual, §3 (Remote Operation).
    """

    def __init__(self, name: str, port: int, con):
        super().__init__(name, port, con)
        self.locked:        bool  | None = None
        self.frequency_err: float | None = None
        self.cell_temp:     float | None = None
        self.signal_level:  float | None = None

    def perform_iteration(self):
        with self._slot():
            try:
                resp = self._q('LOCK?').strip()
                self.locked = resp in ('1', 'ON', 'LOCK')
            except Exception:
                self.locked = None
            for attr, cmd in [
                ('frequency_err', 'FERR?'),
                ('cell_temp',     'CTEM?'),
                ('signal_level',  'LSIG?'),
            ]:
                try:
                    setattr(self, attr, float(self._q(cmd)))
                except (ValueError, Exception):
                    setattr(self, attr, None)
