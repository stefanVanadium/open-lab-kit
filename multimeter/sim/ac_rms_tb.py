"""Ideal external AD8436 coupling network; not an AD8436 converter model.

Run: NGLIB=/path/to/libngspice.so.0 python3 ac_rms_tb.py
The AC transfers are cross-checked against ngspice. Core RMS is integrated
numerically over a settled cycle; startup and converter dynamics are excluded.
"""
import cmath
import math
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CA, RA = 1e-6, 10e6
CB, RB = 10e-6, 8e3
CASES = {"open": (False, False), "CAC bypass": (True, False),
         "both bypass": (True, True)}


def transfer(freq, bypass_a, bypass_b):
    s = 2j * math.pi * freq
    def highpass(rc):
        return s * rc / (1 + s * rc)
    return (1 if bypass_a else highpass(RA * CA)) * (1 if bypass_b else highpass(RB * CB))


def integrated_rms(dc, ac_rms, h, samples=20000):
    return math.sqrt(sum((dc + math.sqrt(2) * ac_rms * abs(h) *
                          math.sin(2 * math.pi * i / samples + cmath.phase(h))) ** 2
                         for i in range(samples)) / samples)


def spice_response(freq, bypass_a, bypass_b):
    with tempfile.TemporaryDirectory(prefix="ac_rms_") as tmp:
        ac_data = Path(tmp) / "ac.dat"
        dc_data = Path(tmp) / "dc.dat"
        cir = Path(tmp) / "test.cir"
        # Ideal voltage-controlled buffer isolates the two high-pass sections.
        first = 'Rba src ain 1u' if bypass_a else 'Ca src ain 1u'
        second = 'Rbb buf core 1u' if bypass_b else 'Cb buf core 10u'
        cir.write_text(f'''AD8436 external coupling only
Vsrc src 0 DC 1 AC 1
{first}
Ra ain 0 10Meg
Ebuf buf 0 ain 0 1
{second}
Rb core 0 8k
.control
set wr_singlescale
set wr_vecnames
ac lin 1 {freq} {freq}
wrdata {ac_data} v(core)
op
wrdata {dc_data} v(core)
quit
.endc
.end
''')
        proc = subprocess.run([sys.executable, str(HERE / 'ng.py'), str(cir)],
                              capture_output=True, text=True, check=True)
        if not ac_data.is_file() or not dc_data.is_file():
            raise RuntimeError(f"ngspice failed: {proc.stdout} {proc.stderr}")
        rows = ac_data.read_text().splitlines()
        values = [float(x) for x in rows[-1].split()]
        dc = float(dc_data.read_text().splitlines()[-1].split()[-1])
        return complex(values[1], values[2]), dc


def main():
    print('Ideal external network, settled core input; source AC = 1 Vrms, DC = 1 V')
    print('configuration       freq    |H|       pure AC   pure DC   mixed RMS')
    for name, (a, b) in CASES.items():
        for freq in (20, 100000):
            h = transfer(freq, a, b)
            actual, dc = spice_response(freq, a, b)
            assert abs(actual - h) < 1e-6, (name, freq, actual, h)
            assert abs(dc - (1.0 if a and b else 0.0)) < 1e-6
            ac = integrated_rms(0, 1, h)
            pure_dc = integrated_rms(dc, 0, h)
            mixed = integrated_rms(dc, 1, h)
            assert abs(mixed - math.hypot(dc, abs(h))) < 1e-9
            print(f'{name:18s} {freq:6g} Hz {abs(h):.6f}  {ac:.6f}  {pure_dc:.6f}  {mixed:.6f}')
    print('PASS: ngspice AC transfers, DC operating points and numerical RMS checks')


if __name__ == '__main__':
    main()
