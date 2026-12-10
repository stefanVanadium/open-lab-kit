# Firmware notes

Planned, not written. STM32H723ZGT6 (Cortex-M7, 3 × FDCAN, Ethernet MAC, USB FS). Limits the firmware must respect, from the datasheets in `datasheets/`:

## Hardware paths that firmware must not be the only protection for
- **E-stop and bus opening are hardware** (base.md SW7): the firmware only reads `ESTOP#`, `PGD` and `DC-OK`. It cannot close the bus while the E-stop button is pressed or the latch is tripped.
- **Supply remote ON-OFF:** the switch FET gate is low at reset, so the supply stays off until the firmware enables it. Enable only after clocks, CAN and the bus-voltage/current ADC channels are checked.
- **Supply `DC-OK`** (TTL, `4.5–5.5 V` on, UHP-1000 datasheet p5) must be high before the bus is allowed to close.

## Power budget manager
- Cap: `1000 W` when the front-panel mains setting is 230 V, `700 W` otherwise (UHP-1000 datasheet p3, static characteristic). Never grant above the cap, and never above `21 A` of measured bus current.
- A module boots at `≤ 3 W` (MODULE_INTERFACE §2) and asks for a class; the grant is a CAN-FD message, refusal is logged and shown.
- Derate at `75 °C` supply case, open the bus at `85 °C` (targets, base.md SW10).

## CAN-FD and network
- `1 Mbit/s` arbitration, `5 Mbit/s` data. The base owns node-ID assignment and the directory (64-bit module ID → node ID).
- SCPI over TCP port `5025` (as in multimeter.md), one instrument per module, bridged to CAN-FD; mDNS name per module. USB-C CDC carries the same SCPI.
- Wi-Fi co-processor protocol (`ESP-AT` or `ESP-Hosted`) is not chosen (base.md, open question 9).
