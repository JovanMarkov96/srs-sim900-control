from contextlib import contextmanager


class SIMDevice:
    """Base class for any SRS SIM9xx module installed in a SIM900 mainframe.

    Subclasses implement perform_iteration() and any public API they need.
    Use the _slot() context manager to bracket all VISA I/O for a single
    iteration — it sends CONN on entry and the escape string on exit.
    """

    ESCAPE = '"xyz"'

    def __init__(self, name: str, port: int, con):
        """
        Parameters
        ----------
        name : str   Label for log messages.
        port : int   SIM900 slot number (1–8).
        con  :       Open PyVISA resource for the SIM900 mainframe.
        """
        self.name = name
        self.port = port
        self.con = con
        print(f'[SIM900] {self.__class__.__name__} "{name}" registered on port {port}.')

    @contextmanager
    def _slot(self):
        """Context manager: enter CONN-forwarded mode and exit on __exit__."""
        self.con.write(f'CONN {self.port},{self.ESCAPE}')
        try:
            yield
        finally:
            self.con.write(self.ESCAPE)

    def _q(self, cmd: str) -> str:
        """Send a query while already inside _slot()."""
        return self.con.query(cmd).strip()

    def _w(self, cmd: str):
        """Send a write while already inside _slot()."""
        self.con.write(cmd)

    def perform_iteration(self):
        """Called by SIM900.run() every loop iteration. Override in subclasses."""
