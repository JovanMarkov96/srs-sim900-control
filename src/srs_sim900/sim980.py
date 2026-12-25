from .device import SIMDevice


class SIM980(SIMDevice):
    """SRS SIM980 Summing Amplifier (8 inputs, individually gated and scaled).

    Output = Σ (gain_n × input_n) + offset

    Live readouts (updated every iteration):
        output   float | None  — live output value (V), ODAT?

    Queued writes:
        set_input_gain(ch, gain)  — GINP <ch>,<gain>  (ch = 1–8)
        set_offset(v)             — OFFS <v>

    Reference: SRS SIM980 manual, §3 (Remote Operation).
    """

    N_INPUTS = 8

    def __init__(self, name: str, port: int, con):
        super().__init__(name, port, con)
        self.output: float | None = None
        self._cmds: list[str] = []   # full SCPI strings to write next iteration

    def perform_iteration(self):
        with self._slot():
            try:
                self.output = float(self._q('ODAT?'))
            except ValueError:
                self.output = None
            cmds, self._cmds = self._cmds, []
            for cmd in cmds:
                self._w(cmd)

    def set_input_gain(self, ch: int, gain: float):
        """Queue gain change for input *ch* (1–8): GINP <ch>,<gain>."""
        if not 1 <= ch <= self.N_INPUTS:
            raise ValueError(f'Channel must be 1–{self.N_INPUTS}')
        self._cmds.append(f'GINP {ch},{gain:.6f}')

    def set_offset(self, volts: float):
        """Queue output offset change (V): OFFS <v>."""
        self._cmds.append(f'OFFS {volts:.6f}')
