# AD8436 input coupling bench

The exported schematic netlist has OUT_BUF → CAC 1 µF → RMS_IN, with R70 10 MΩ from RMS_IN to IGND. The AD8436 input buffer is a follower; its IBUFOUT goes through C71 10 µF to the RMS core input, represented here by 8 kΩ to IGND. Both capacitors block DC. A bypass across CAC alone does **not** make this an AC+DC RMS measurement: C71 still blocks DC. Bypassing both creates the necessary DC path. An alternative is to bypass CAC and switch IBUFOUT directly to RMS. This is a proposed experiment, not a schematic change.

`ac_rms_tb.py` models only this external linear network, with an ideal buffer and ideal switches, capacitors and source. It checks complex AC transfers and DC operating points with ngspice and numerically integrates the steady-state core waveform. It does not simulate the AD8436 RMS converter, its output, offsets, accuracy, settling, saturation, crest factor, or the real buffer. The DC result assumes fully settled capacitors: CAC/R70 has a nominal 10 s time constant and C71/8 kΩ has 80 ms, so transitions can take much longer than a measurement cycle. IGND is the reference; the source is assumed ideal.

Reproduce from this directory, using KiCad's ngspice library where applicable:

```sh
NGLIB=/app/lib/libngspice.so.0 python3 ac_rms_tb.py
```

With KiCad Flatpak, from the checkout root:

```sh
flatpak run --filesystem=/tmp --command=sh org.kicad.KiCad -c 'cd multimeter/sim; NGLIB=/app/lib/libngspice.so.0 python3 ac_rms_tb.py'
```

Source is 1 Vrms sine and/or 1 V DC. Open means both bypasses open, so both capacitors remain in circuit. Mixed includes both source components.

```text
configuration       freq    |H|       pure AC   pure DC   mixed RMS
open                   20 Hz 0.995089  0.995089  0.000000  0.995089
open               100000 Hz 1.000000  1.000000  0.000000  1.000000
CAC bypass             20 Hz 0.995089  0.995089  0.000000  0.995089
CAC bypass         100000 Hz 1.000000  1.000000  0.000000  1.000000
both bypass            20 Hz 1.000000  1.000000  1.000000  1.414214
both bypass        100000 Hz 1.000000  1.000000  1.000000  1.414214
PASS: ngspice AC transfers, DC operating points and numerical RMS checks
```

The 20 Hz loss is approximately 0.49%, mainly C71 and the 8 kΩ core load. Values at 100 kHz describe only the coupling network, not the converter or front-end bandwidth. The ideal RMS calculation uses the waveform at the core; it does not validate conversion. The official ADI vendor model requires affirmative license acceptance and is not present in the worktree; it was not downloaded or used.

## Design implications

- Keep the bypasses default-open. For an AC+DC mode, evaluate bypassing both capacitors or bypassing CAC with an explicitly switched direct buffer-to-RMS path. Characterize DC offsets and input/common-mode and output ranges before selecting the circuit. Switch leakage into the 10 MΩ node can create significant offset; evaluate leakage over voltage and temperature, on-resistance, charge injection, switching transients, and settling. A switched path needs safe startup and mode-change behavior.
- AD8436 [Rev. E data sheet](https://www.analog.com/media/en/technical-documentation/data-sheets/ad8436.pdf) Figure 33 and the evaluation board's INCOUP configuration are useful references. Its specified supply range is ±2.4 to ±18 V; advertised full scale is 3 Vrms / 8.5 Vpp. The 65 kHz additional 1% bandwidth figure is at 300 mVrms under the stated test conditions, not a 100 kHz full-scale guarantee. Crest factor 10 must not be interpreted as available at 2.5 Vrms: peak input and headroom limit the combination.
- The current OPA2188 front-end simulations are in `afe_tb.py` and `results_afe.json`; these curves are separate from this ideal coupling test. As a candidate experiment, [OPA2192](https://www.ti.com/lit/ds/symlink/opa2192.pdf) specifies nominal 10 MHz GBW and 20 V/µs slew rate. A one-pole estimate at gain 1 gives about 100% response at 100 kHz, but at gain 101 gives approximately 70.4% (−3.05 dB). For a 2.5 Vrms sine at 100 kHz the required output slew is about 2.22 V/µs; that comparison alone does not establish distortion or headroom. Lower gain with lower input attenuation is a viable experiment, subject to input protection, dynamic range, noise, stability, and overload checks. Neither the amplifier estimate nor this bench guarantees 100 kHz full-scale accuracy.

Validate the complete path with an authorized vendor model and bench measurements across frequency, amplitude, DC offset, temperature and mode transitions before hardware signoff.
