from .device import SIMDevice


class SIM9B1(SIMDevice):
    """SRS SIM9B1 Prototype Kit (blank single-wide module).

    No standard command set — add custom commands via perform_iteration().
    Subclass this and implement perform_iteration() for your specific circuit.

    Example
    -------
    class MyCustomModule(SIM9B1):
        def perform_iteration(self):
            with self._slot():
                self.value = float(self._q('MEAS?'))
    """

    def perform_iteration(self):
        pass   # no-op until subclassed with a real implementation


class SIM9B2(SIM9B1):
    """SRS SIM9B2 Prototype Kit (blank double-wide module).

    Same base class as SIM9B1; no standard command set.
    """
