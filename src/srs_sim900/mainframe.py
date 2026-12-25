import time
import pyvisa

from .device import SIMDevice


class SIM900:
    """SRS SIM900 Mainframe controller.

    Manages a VISA connection to the SIM900 and runs a poll loop over all
    registered SIM9xx module objects.

    Usage
    -----
    mainframe = SIM900('GPIB0::2::INSTR')
    pid  = mainframe.add_device(SIM960, 'pid',  port=1)
    vsrc = mainframe.add_device(SIM928, 'vsrc', port=2)

    t = threading.Thread(target=mainframe.run, daemon=True)
    t.start()
    ...
    mainframe.stop()

    All command mnemonics and units are from:
      SRS SIM900 Operation and Service Manual, Revision 2.0, August 23 2006.
    """

    # Timebase lock tokens returned by LOCK? (§2.5.9, LOCK?)
    LOCK_FREE    = 0
    LOCK_LOCKING = 1
    LOCK_LOCKED  = 2
    LOCK_FAULT   = 3

    def __init__(self, resource: str, poll_interval: float = 0.05):
        """
        Parameters
        ----------
        resource      : PyVISA resource string, e.g. ``'GPIB0::2::INSTR'``
                        or ``'ASRL3::INSTR'`` for RS-232.
        poll_interval : Seconds to sleep between full sweeps of all devices.
        """
        rm = pyvisa.ResourceManager()
        self.con = rm.open_resource(resource)
        # Exit any stale CONN-forwarded mode left by a prior crash (§2.4.2).
        # The SIM900 stays in forwarded mode until the escape string arrives,
        # so without this the first *IDN? returns the submodule identity.
        self.con.write(SIMDevice.ESCAPE)
        idn = self.con.query('*IDN?').strip()
        print(f'[SIM900] Connected: {idn}')

        self.devices: dict[str, SIMDevice] = {}
        self.running = False
        self._poll_interval = poll_interval

    # ------------------------------------------------------------------
    # Module registration
    # ------------------------------------------------------------------

    def add_device(self, device_class: type, name: str, port: int) -> SIMDevice:
        """Instantiate *device_class* in slot *port* and register it in the run loop.

        Parameters
        ----------
        device_class : Subclass of SIMDevice (e.g. SIM960, SIM928).
        name         : Arbitrary label used in log messages and as dict key.
        port         : Slot number 1–8, or 9 for the rear-panel Remote SIM port.

        Returns the new device object so callers can keep a reference.
        """
        dev = device_class(name=name, port=port, con=self.con)
        self.devices[name] = dev
        return dev

    # ------------------------------------------------------------------
    # Run loop
    # ------------------------------------------------------------------

    def run(self):
        """Block and poll all registered devices until stop() is called.

        Intended to run in a daemon thread.
        """
        self.running = True
        while self.running:
            for dev in self.devices.values():
                try:
                    dev.perform_iteration()
                except Exception as e:
                    print(f'[SIM900] Error on port {dev.port} ({dev.name}): {e}')
            time.sleep(self._poll_interval)

    def stop(self):
        """Signal the run loop to exit after the current sweep."""
        self.running = False

    # ------------------------------------------------------------------
    # Housekeeping — power supply (§2.5.9)
    # Note: VMON returns millivolts, IMON milliamps, PMON milliwatts.
    # ------------------------------------------------------------------

    def get_supply_voltage(self) -> float:
        """Return mainframe primary supply voltage in volts. VMON? (nominally 24 V)."""
        return float(self.con.query('VMON?').strip()) / 1000.0

    def get_supply_current(self) -> float:
        """Return mainframe primary supply current in amps. IMON?"""
        return float(self.con.query('IMON?').strip()) / 1000.0

    def get_supply_power(self) -> float:
        """Return mainframe primary supply power in watts. PMON?"""
        return float(self.con.query('PMON?').strip()) / 1000.0

    def get_undervoltage(self) -> bool:
        """Return True if any output voltage is below nominal. UNDV?"""
        return self.con.query('UNDV?').strip() in ('1',)

    # ------------------------------------------------------------------
    # Housekeeping — timebase (§2.5.9)
    # ------------------------------------------------------------------

    def get_timebase_input_detected(self) -> bool:
        """Return True if an external 10 MHz signal is present at TIMEBASE IN. TBIN?"""
        return self.con.query('TBIN?').strip().upper() in ('1', 'TRUE')

    def get_timebase_lock_status(self) -> int:
        """Return PLL lock status integer: 0=FREE, 1=LOCKING, 2=LOCKED, 3=FAULT. LOCK?"""
        raw = self.con.query('LOCK?').strip().upper()
        mapping = {'FREE': 0, 'LOCKING': 1, 'LOCKED': 2, 'FAULT': 3}
        return mapping.get(raw, int(raw) if raw.isdigit() else 0)

    def is_timebase_locked(self) -> bool:
        """Return True if the PLL is successfully locked to the external reference."""
        return self.get_timebase_lock_status() == self.LOCK_LOCKED

    # ------------------------------------------------------------------
    # Housekeeping — elapsed time and DIP switches (§2.5.9)
    # ------------------------------------------------------------------

    def get_elapsed_time(self) -> float:
        """Return time elapsed since power-on in seconds.

        TICK? returns counts of 50 ms each; maximum ~6.8 years before wrap.
        """
        return float(self.con.query('TICK?').strip()) * 0.05

    def get_dip_switches(self, bit: int = None) -> int:
        """Return rear-panel DIP switch state. DIPS? [bit]

        With no argument returns the full integer.  Pass *bit* (0-based) to
        read a single switch position.
        """
        cmd = f'DIPS? {bit}' if bit is not None else 'DIPS?'
        return int(self.con.query(cmd).strip())

    # ------------------------------------------------------------------
    # Module-present detection via CTS (§2.6.2.17)
    # SIM ports (1–9) have a pull-down on CTS; a module drives it high.
    # CTCR? bit for port p = 2^p.
    # ------------------------------------------------------------------

    def get_module_present(self, port: int) -> bool:
        """Return True if a SIM module is detected in *port* (1–8).

        Uses the CTS condition register (CTCR?) as a presence detector.
        Only valid for SIM ports 1–9; always True for RS-232 ports A–D.
        """
        ctcr = int(self.con.query(f'CTCR? {port}').strip())
        return bool(ctcr)

    def get_all_present_ports(self) -> list[int]:
        """Return a list of slot numbers (1–8) where a module is detected."""
        ctcr = int(self.con.query('CTCR?').strip())
        return [p for p in range(1, 9) if ctcr & (1 << p)]

    # ------------------------------------------------------------------
    # Status registers (§2.5.7 / §2.6.2)
    # ------------------------------------------------------------------

    def get_sim_status(self, port: int = None) -> int:
        """Query the SIM Status Condition Register (SSCR?).

        Returns the −STATUS line state: 1 = status asserted by module.
        Pass *port* to read a single port's bit, or None for the full register.
        """
        cmd = f'SSCR? {port}' if port is not None else 'SSCR?'
        return int(self.con.query(cmd).strip())

    def get_comm_errors(self, port: int = None) -> int:
        """Query and clear the Comm Error Status Register (CESR?).

        Clears the register (or single bit) on read.
        """
        cmd = f'CESR? {port}' if port is not None else 'CESR?'
        return int(self.con.query(cmd).strip())

    def get_timeout_status(self, port: int = None) -> int:
        """Query and clear the Timeout Status Register (TOSR?).

        A set bit means a write to that port's output queue timed out.
        """
        cmd = f'TOSR? {port}' if port is not None else 'TOSR?'
        return int(self.con.query(cmd).strip())

    def get_overflow_status(self, port: int = None) -> int:
        """Query and clear the Input Overflow Status Register (IOSR?).

        A set bit means that port's 512-byte input buffer overflowed.
        """
        cmd = f'IOSR? {port}' if port is not None else 'IOSR?'
        return int(self.con.query(cmd).strip())

    def get_last_execution_error(self) -> int:
        """Return the last execution error code. LEXE?

        0 = no error.  Codes 1–8 defined in §2.5.10 LEXE?.
        """
        return int(self.con.query('LEXE?').strip())

    def get_last_command_error(self) -> int:
        """Return the last command/parser error code. LCME?

        0 = no error.  Codes 1–28 defined in §2.5.10 LCME?.
        """
        return int(self.con.query('LCME?').strip())

    def clear_status(self):
        """Clear all event status registers (*CLS).

        Clears SSEV, ESR, CESR, FCSR, PDPR, TOSR, IOSR, CTSR.
        """
        self.con.write('*CLS')

    # ------------------------------------------------------------------
    # Initialization sequence (from §3 communications examples)
    # ------------------------------------------------------------------

    def initialize(self, baud: int = 9600, gpib: bool = True):
        """Run the recommended startup sequence from the SRS communications examples (§3).

        This performs what the C example openMainframe() does:
          *RST, CEOI/EOIX for GPIB, set all ports to *baud*, TERM D,LF,
          FLSH (flush all buffers), SRST (reset all module interfaces).

        Parameters
        ----------
        baud : int   Baud rate to set on all ports (default 9600).
        gpib : bool  True if connected via GPIB (enables CEOI/EOIX), False for RS-232.
        """
        self.con.write('*RST')
        if gpib:
            self.con.write('CEOI ON')
            self.con.write('EOIX ON')
        for p in range(1, 0xC):          # ports 1–B
            self.con.write(f'BAUD {p:X},{baud}')
        self.con.write('TERM D,LF')
        self.con.write('FLSH')            # flush all port I/O buffers
        self.con.write('SRST')            # reset all module interfaces

    def set_passthrough(self, ports: list[int] = None, enable: bool = True):
        """Enable or disable MSG pass-through for a list of ports. RPER (§2.6.1.2)

        When enabled, data arriving from a port is immediately wrapped into a
        MSG packet and forwarded to the host — no polling needed.

        Parameters
        ----------
        ports  : list of slot integers (1–8), or None to apply to all slots 1–8.
        enable : True to enable, False to disable.
        """
        if ports is None:
            ports = list(range(1, 9))
        for p in ports:
            self.con.write(f'RPER {p},{1 if enable else 0}')

    # ------------------------------------------------------------------
    # Interface / maintenance (§2.5.10)
    # ------------------------------------------------------------------

    def reset(self):
        """Reset mainframe to default configuration (*RST).

        Does NOT reset individual SIM modules; use reset_port() for that.
        """
        self.con.write('*RST')

    def reset_port(self, port: int = None):
        """Send SIM Reset (100 ms break) to *port*, or all ports if None. SRST

        On receiving the break, a SIM flushes its input buffer, resets its
        command parser, and returns to 9600 baud.
        """
        cmd = f'SRST {port}' if port is not None else 'SRST'
        self.con.write(cmd)

    def flush_port(self, port: int = None):
        """Flush both input buffer and output queue for *port* (or all). FLSH"""
        cmd = f'FLSH {port}' if port is not None else 'FLSH'
        self.con.write(cmd)

    # ------------------------------------------------------------------
    # Direct port messaging — for one-off queries outside the poll loop
    # ------------------------------------------------------------------

    def send_to_port(self, port: int, message: str):
        """Send *message* + LF to slot *port* using a definite-length block. SNDT (§2.5.3)

        Uses the ``#3NNN<data>`` block format from the manual's C example so that
        message bytes are never misinterpreted as SNDT command syntax.
        Useful for setup commands that don't need to run every poll iteration.
        """
        n = len(message)
        self.con.write(f'SNDT {port:X},#3{n:03d}{message}')

    def query_port(self, port: int, message: str, n_bytes: int = 80) -> str:
        """Send *message* to *port* and retrieve its response. SNDT + GETN? (§2.5.3)

        GETN? returns a definite-length binary block: ``#Naaa<data>``
        where N = digit count of the byte count field, aaa = actual byte count.
        Returns the payload as a stripped string.
        """
        self.send_to_port(port, message)
        raw = self.con.query(f'GETN? {port},{n_bytes}').strip()
        if raw.startswith('#') and len(raw) >= 3:
            n_digits = int(raw[1])
            n_bytes_actual = int(raw[2:2 + n_digits])
            payload = raw[2 + n_digits:2 + n_digits + n_bytes_actual]
            return payload.strip()
        return raw
