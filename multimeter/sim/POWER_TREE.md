# Power tree: bounded sensitivity, not sign-off

`power_tree_tb.py` exercises assumed output-current response and effective output-capacitance corners with ngspice. The model is a fictitious first-order current servo with feedback gain 1000 A/V. Its response times are chosen for sensitivity, not fitted to vendor data or measured boards. It does not model switching, real regulator control loops, current limits, output ESR/ESL, dropout, input disturbance, start-up, thermal effects, or noise. It cannot establish phase margin, loop stability, device compliance, or a worst-case transient envelope. In particular PS1 is an **unregulated** converter; its fictional servo is solely a common numerical stress comparison, not a model of its actual regulation. No acceptance threshold can be inferred from these numbers.

Schematic netlist component values used as nominal local lumped capacitance: U2 C7 10 µF (other +3V3 loads and capacitors omitted); U3 C10 1 µF + C11 100 nF; U62 C173 1 µF + C174 10 µF + C155/C157/C159/C161/C163/C165/C184 700 nF; PS3 C3/C12/C92/C93/C94/C95 = 52.11 µF on +12V. These sums omit routing, frequency dependence and other capacitors; 50% is an illustrative derating, not measured effective capacitance. PS1 10 µF is hypothetical across its two output pins, not the actual schematic load: C13 and C14 return to GNDA and there is no PS1 output center tap. Load steps are assumed, not measured operating currents.

**Blocking topology discrepancy:** PS1 B1212S-2WR2 is a single-output 12 V converter. Its +Vo and -Vo are wired to +12VA and -12VA, respectively; neither supplies a center reference to GNDA. It therefore cannot be assumed to provide ±12 V relative to GNDA. Confirm the exact purchased manufacturer/part and pinout, choose an appropriate dual-output supply or other valid topology, and re-evaluate decoupling and isolation. The PS1 simulation only addresses a hypothetical 12 V across its terminals; it does not validate ± rails. [Mornsun series application and output configurations](https://www.mornsun-power.com/public/uploads/pdf/B_S-2WR2.pdf), [single-output product listing](https://www.lcsc.com/product-detail/C909788.html).

LP5907 is rated 250 mA and TI specifies at least 1 µF input and a 1 µF output ceramic for the stated conditions; verify actual effective capacitance, placement and load on U3 and U62 against the [TI datasheet](https://www.ti.com/lit/ds/symlink/lp5907.pdf). Verify U2 output capacitor ESR and minimum effective capacitance against the exact AMS1117 manufacturer's datasheet; nominal capacitance is not a stability proof. Verify PS3 output capacitance, current, startup, remote-control and loading against the exact [SKM10C-12 specification](https://www.meanwell.com/Upload/PDF/SKM10/SKM10%2CDKM10-spec.pdf). No datasheet maximum transient response time was established for these assumed corners.

## Reproduction and observed ranges

Run from the repository root:

```sh
flatpak run --filesystem=/tmp --command=sh org.kicad.KiCad -c 'cd multimeter/sim; NGLIB=/app/lib/libngspice.so.0 python3 power_tree_tb.py'
```

Observed, across the two indicated capacitances and assumed response constants (each includes both step directions):

| Device | Assumed step | Effective C | Assumed tau | Lowest–highest output |
|---|---:|---:|---:|---:|
| U2 | 50→300 mA | 5–10 µF | 10–100 µs | 3.2676–3.3320 V |
| U3 | 10→100 mA | 0.55–1.1 µF | 10–100 µs | 3.2820–3.3179 V |
| U62 | 10→100 mA | 5.85–11.7 µF | 10–100 µs | 3.2891–3.3108 V |
| PS1 | 30→120 mA | 5–10 µF | 100–1000 µs | 11.9601–12.0397 V |
| PS3 | 100→500 mA | 26.055–52.11 µF | 100–1000 µs | 11.9217–12.0772 V |

## 48 V standby budget

U61 MP9486 feeds +5V_SB and U62. The 243 kΩ/10 kΩ feedback divider draws about 19.8 µA at 5 V (0.099 mW). The [MP9486 datasheet](https://www.monolithicpower.com/en/documentview/productdocument/index/version/2/document_type/Datasheet/lang/EN/sku/MP9486/document_id/3751/) specifies 170 µA typical and 240 µA maximum quiescent current for **no load, DIM low, FB = 250 mV**: at 48 V these correspond to 8.16 and 11.52 mW input. EN and DIM are tied together in this design, so that test condition is not established as the operating standby condition. Do not add that current blindly to a loaded efficiency estimate: it may double-count losses.

For actual standby use, calculate `P48 = (5 V × I_5V_total) / efficiency`, where total includes U62 input current, all 5 V loads and the divider, and efficiency must be measured or supported at the actual low load and 48 V. Then `I48 = P48 / 48 V`; include any other direct 48 V loads separately. The actual load, low-load efficiency, EN/DIM state, and supply leakage are unresolved, so no complete standby current or pass/fail budget is claimed.

Before approval: resolve PS1 topology; establish rail current and transient limits, capacitor effective values/ESR, and device-specific operating limits; measure output and input with realistic steps and start-up on hardware; obtain validated vendor models or loop measurements where stability margins are needed; measure 48 V input standby current under each real state. These simulations do not replace those gates.
