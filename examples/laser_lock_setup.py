"""
Typical laser-lock wiring for a SIM900 rack:
  Slot 1 — SIM960  PID controller (PDH servo)
  Slot 2 — SIM928  Isolated voltage source (piezo driver)
  Slot 3 — SIM970  Quad voltmeter (signal monitoring)
  Slot 4 — SIM980  Summing amplifier (mix error signal + offset)
  Slot 5 — SIM922  Temperature monitor (diode sensors)
"""
import threading
import time

from srs_sim900 import SIM900, SIM928, SIM960, SIM970, SIM980, SIM922

# --- Connect to mainframe (adjust resource string to your GPIB address) ---
mainframe = SIM900('GPIB0::2::INSTR', poll_interval=0.05)

pid  = mainframe.add_device(SIM960, 'pid',   port=1)
vsrc = mainframe.add_device(SIM928, 'vsrc',  port=2)
volt = mainframe.add_device(SIM970, 'volt',  port=3)
summ = mainframe.add_device(SIM980, 'summ',  port=4)
temp = mainframe.add_device(SIM922, 'temp',  port=5)

# --- Configure PID ---
pid.set_gain(p=1.0, i=50.0, d=0.0)
pid.set_setpoint(0.0)
pid.enable_p(True)
pid.enable_i(True)
pid.enable_d(False)
pid.set_pid_enabled(True)

# --- Set piezo to midrange and enable output ---
vsrc.set_voltage(0.0)
vsrc.set_output(True)

# --- Start the poll loop ---
t = threading.Thread(target=mainframe.run, daemon=True)
t.start()

print('Mainframe running. Press Ctrl-C to stop.')
try:
    while True:
        time.sleep(0.5)
        print(
            f'PID  in={pid.measure or 0:+.4f} V  out={pid.output or 0:+.4f} V | '
            f'VSRC={vsrc.output_level or 0:+.4f} V | '
            f'T[1]={temp.temperature[0]} K'
        )
except KeyboardInterrupt:
    pass
finally:
    mainframe.stop()
    print('Stopped.')
