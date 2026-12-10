# Firmware notes

Pre-schematic: these are the limits the firmware has to respect, taken from `smu.md`. Nothing is implemented.

## Boot
1. Bus side: MCU starts with the output relay open, the OPA548 E/S low and the two isolated 24 V modules off (remote pin low). CAN-FD: announce the module ID, ask the base module for the 40 W class (`smu.md` P2).
2. After the grant: enable the isolated modules, wait for ±24 V and the ±15 V rails, then read the ID register of both ADS1262 and write the AD5781 and DAC80502 to zero output and zero limits.
3. Load the calibration constants from the floating-side `M24C64` (CRC), zero-offset calibration of every range with the output open (`smu.md`, leakage note).

## Rules the firmware must respect
- **Range change:** output off first (E/S low, then the output relay open), then change the range relay, wait for the relay (4 ms operate time max, TQ2SA datasheet) plus settling, zero the offset, then close the relay and enable. A range relay never switches with current flowing: its rating is 2 A at 30 V DC, resistive.
- **Sink derating (F10):** limit the sink current to 25 W / (24 V + |V|) at all times (1.0 A up to |V| = 1 V, 0.57 A at 20 V). The OPA548 hardware limit does not know the sink corner; this limit is firmware plus the NTC.
- **Thermal:** foldback of the sink and source limits from 70 °C on the heatsink NTC; the hardware latch at 85 °C is cleared only by a deliberate reset. Never rely on the OPA548 thermal shutdown (the datasheet says continuous operation in shutdown degrades reliability).
- **E-stop:** firmware does not clear the E-stop latch while ESTOP# is low, and never closes the output relay without the hardware E-stop-OK being true.
- **Limits:** the current limit setpoint is never above the range full scale (hardware limit 1.3 A, `smu.md` S4); the voltage limit is never above 20 V.
- **Measurement:** both ADS1262 are started by the same START signal; read V and I from the same conversion pair. Default 20 SPS, sinc4 (0.229 µV rms at gain 1, ADS1262 Table 8-1).
- **External voltage:** if either sense reading is above ±24 V with the output off, show a warning and stay off.
