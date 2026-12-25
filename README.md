# srs-sim900-control

Python control library for the **SRS SIM900 Mainframe** and its SIM9xx plug-in modules.

All communication goes through the SIM900 GPIB/RS-232 interface using the
CONN-forwarded-mode protocol.  A single background thread runs the mainframe
poll loop; the GUI thread interacts with module objects through thread-safe queues.

## Supported modules

| Class | Instrument | Function |
|---|---|---|
| `SIM910` | SIM910 JFET Preamplifier | Low-noise voltage preamp |
| `SIM911` | SIM911 BJT Preamplifier | Low-noise voltage preamp |
| `SIM922` | SIM922 Diode Temperature Monitor | 4-ch diode thermometry (K) |
| `SIM923` | SIM923 Platinum RTD Monitor | 4-ch PT100/PT1000 thermometry |
| `SIM928` | SIM928 Isolated Voltage Source | ±20 V piezo/bias driver |
| `SIM960` | SIM960 Analog PID Controller | Laser lock / servo |
| `SIM970` | SIM970 Quad Digital Voltmeter | 4-ch voltage monitor |
| `SIM980` | SIM980 Summing Amplifier | 8-input weighted sum |

## Installation

```bash
pip install srs-sim900-control
```

Or from source:

```bash
git clone https://github.com/JovanMarkov96/srs-sim900-control.git
cd srs-sim900-control
pip install -e .
```

## Quick start

```python
import threading
from srs_sim900 import SIM900, SIM928, SIM960, SIM970

mainframe = SIM900('GPIB0::2::INSTR')

# Register modules by slot
pid  = mainframe.add_device(SIM960, 'pid',  port=1)   # PID controller in slot 1
vsrc = mainframe.add_device(SIM928, 'vsrc', port=2)   # Piezo driver in slot 2
volt = mainframe.add_device(SIM970, 'volt', port=3)   # Voltmeter in slot 3

# Configure PID
pid.set_gain(p=1.0, i=50.0, d=0.0)
pid.set_setpoint(0.0)
pid.set_pid_enabled(True)

# Enable the voltage source
vsrc.set_voltage(0.0)
vsrc.set_output(True)

# Start the poll loop in a background thread
t = threading.Thread(target=mainframe.run, daemon=True)
t.start()

import time
while True:
    time.sleep(0.1)
    print(f'PID  in={pid.measure:.4f} V  out={pid.output:.4f} V')
    print(f'VSRC level={vsrc.output_level:.4f} V')
    print(f'CH1={volt.voltage[0]:.4f} V  CH2={volt.voltage[1]:.4f} V')
```

## Architecture

```
SIM900 (mainframe)
 └── run()  ←─ background thread
      ├── SIM9xx.perform_iteration()   ← enters CONN, does I/O, exits
      ├── SIM9xx.perform_iteration()
      └── ...

GUI thread
 └── module.set_*(...)   ← queues commands picked up next iteration
 └── module.state_attr   ← reads last measured value (GIL-safe)
```

## Communication protocol

The SIM900 multiplexes all slot I/O over a single VISA connection using
*CONN-forwarded mode*:

```
HOST → SIM900:  CONN <port>,"xyz"     # enter forwarded mode, escape = "xyz"
HOST → SIM9xx:  MMON?                  # talk directly to the module
SIM9xx → HOST:  <value>
HOST → SIM900:  "xyz"                  # exit forwarded mode
```

A prior crash can leave the mainframe stuck in forwarded mode.  `SIM900.__init__`
sends the escape string unconditionally to clear any stale state before querying `*IDN?`.

## Adding a new module

Subclass `SIMDevice` and implement `perform_iteration()`:

```python
from srs_sim900.device import SIMDevice

class SIM999(SIMDevice):
    def __init__(self, name, port, con):
        super().__init__(name, port, con)
        self.value = None

    def perform_iteration(self):
        with self._slot():
            self.value = float(self._q('MEAS?'))
```

Then pass the class to `mainframe.add_device(SIM999, 'my_module', port=5)`.

## Reference

- SRS SIM900 Mainframe User Manual
- SRS SIM9xx module manuals (§3 Remote Operation in each)
