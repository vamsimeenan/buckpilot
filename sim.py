"""Buck converter netlist, ngspice run and measurements."""
import shutil, subprocess, tempfile
from pathlib import Path
import numpy as np

BOUNDS = {"L": (1e-6, 1e-3), "C": (1e-6, 2e-3), "D": (0.05, 0.95), "f": (5e4, 1e6)}

NETLIST = """* buck converter
Vin in 0 {vin}
Vg g 0 PULSE(0 5 0 10n 10n {ton} {T})
S1 in sw g 0 SWM
.model SWM SW(Ron=0.05 Roff=1Meg Vt=2.5 Vh=0.1)
D1 0 sw DM
.model DM D(Is=1e-6 Rs=0.03 N=1.05)
L1 sw n1 {L}
Rl n1 out 0.05
Resr out c 0.02
C1 c 0 {C}
Rload out 0 {R}
.control
set wr_singlescale
set wr_vecnames
tran {step} {tstop} 0 {step} uic
wrdata out.txt v(out) i(L1) i(Vin)
.endc
.end
"""

def netlist(spec, p, tstop=8e-3):
    T = 1 / p["f"]
    return NETLIST.format(vin=spec["vin"], ton=p["D"] * T, T=T, L=p["L"], C=p["C"],
                          R=spec["vout"] / spec["iout"], step=T / 100, tstop=tstop)

def simulate(spec, p, tstop=8e-3):
    if not shutil.which("ngspice"):
        raise RuntimeError("ngspice not found. Install it with: brew install ngspice")
    T = 1 / p["f"]
    R = spec["vout"] / spec["iout"]
    with tempfile.TemporaryDirectory() as d:
        Path(d, "buck.cir").write_text(netlist(spec, p, tstop))
        r = subprocess.run(["ngspice", "-b", "buck.cir"], cwd=d,
                           capture_output=True, text=True, timeout=120)
        out = Path(d, "out.txt")
        if not out.exists():
            raise RuntimeError("Simulation failed:\n" + r.stderr[-800:])
        t, v, il, iin = np.loadtxt(out, skiprows=1, unpack=True)
    m = t >= t[-1] - 50 * T                       # last 50 switching periods
    avg = lambda y: float(np.trapezoid(y, t[m]) / (t[m][-1] - t[m][0]))
    prev = (t >= t[-1] - 100 * T) & ~m
    pin = avg(spec["vin"] * -iin[m])
    metrics = {
        "vout": avg(v[m]),
        "v_ripple_mv": float(np.ptp(v[m]) * 1000),
        "i_ripple_a": float(np.ptp(il[m])),
        "efficiency": avg(v[m] ** 2 / R) / pin if pin > 0 else 0.0,
        "settled": bool(abs(v[prev].mean() - v[m].mean()) < 0.005 * spec["vout"]),
    }
    tail = t >= t[-1] - 8 * T
    wave = {"time_us": (t[tail] - t[tail][0]) * 1e6, "vout": v[tail], "il": il[tail]}
    return metrics, wave

def failures(spec, m, p=None):
    out = []
    if abs(m["vout"] - spec["vout"]) > 0.01 * spec["vout"]:
        out.append(f"vout {m['vout']:.3f} V, target {spec['vout']} V +/-1%")
    if m["v_ripple_mv"] > spec["ripple_mv"]:
        out.append(f"output ripple {m['v_ripple_mv']:.1f} mV > {spec['ripple_mv']} mV")
    if m["i_ripple_a"] > 0.4 * spec["iout"]:
        out.append(f"inductor ripple {m['i_ripple_a']:.2f} A > {0.4 * spec['iout']:.2f} A")
    if m["efficiency"] < 0.8:
        out.append(f"efficiency {m['efficiency']:.0%} < 80%")
    if not m["settled"]:
        out.append("output has not settled")
    for key, k, scale, unit in [("max_l_uh", "L", 1e6, "uH"), ("max_c_uf", "C", 1e6, "uF"),
                                ("max_f_khz", "f", 1e-3, "kHz")]:
        if p and spec.get(key) and p[k] * scale > spec[key] * 1.001:
            out.append(f"{k} {p[k] * scale:.0f} {unit} > limit {spec[key]} {unit}")
    return out
