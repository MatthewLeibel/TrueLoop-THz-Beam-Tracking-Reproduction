"""E1 mobile-beam hold + E2 RIS instrument boundary. PREREG_JORNET."""
import json, os, sys
import numpy as np
from swc import SWCOptimizer
from thz_test import beam_metrics
KEY = os.environ.get("TRUELOOP_KEY")

if not KEY:
    raise SystemExit(
        "TRUELOOP_KEY is required. Request a free evaluation key at "
        "https://trueloopcompute.com."
    )

class Arr:
    def __init__(self, N, seed):
        self.N = N
        self.r = np.random.default_rng(seed * 6007 + 3)
        self.delta = self.r.uniform(-0.15, 0.15, N)
        self.mu = self.delta.copy()
    def drift(self):
        self.delta += -0.02 * (self.delta - self.mu) + self.r.normal(0, 0.02, self.N)
    def mon(self, trim, noise=0.004):
        return np.clip(0.5 + 0.5 * np.sin(trim + self.delta)
                       + self.r.normal(0, noise, self.N), 0, 1)

def preflight(N, seed):
    a = Arr(N, seed + 30); z = np.zeros(N)
    x = a.mon(z); y = a.mon(z)
    noise = float(np.mean(np.abs(x - y))) + 1e-9
    own, cross = [], []
    for j in range(0, N, max(1, N // 8)):
        b = a.mon(z); zp = z.copy(); zp[j] += 0.2
        p = a.mon(zp); d = np.abs(p - b)
        own.append(float(d[j])); cross.append(float((d.sum() - d[j]) / (N - 1)))
    snr = float(np.mean(own)) / noise
    loc = float(np.mean(own)) / (float(np.mean(cross)) + 1e-9)
    return {"snr": round(snr, 2), "loc": round(loc, 2),
            "pass": bool(snr >= 1.3 and loc >= 1.3)}

def run_e1(N, seed):
    a = Arr(N, seed)
    opt = SWCOptimizer(license_key=KEY, n=N, mode="regulation", target=[0.5] * N)
    trim = np.array(opt.start([0.0] * N))
    g = np.ones(N); gl, pe, lock = [], [], None
    for t in range(120):
        a.drift()
        u_s = -0.30 + 0.60 * t / 119.0
        FF = np.pi * np.arange(N) * u_s
        G, P = beam_metrics(g, FF + trim + a.delta, N, u_s)
        gl.append(G); pe.append(abs(P))
        if lock is None and abs(P) <= 0.1 and G <= 0.3: lock = t + 1
        trim = np.array(opt.step(a.mon(trim).tolist()))
    opt.end()
    return {"g_med": round(float(np.median(gl[10:])), 3),
            "p_med": round(float(np.median(pe[10:])), 3), "lock": lock,
            "g_max": round(float(np.max(gl[10:])), 3)}

def run_e2(seed):
    N = 1024
    out = {}
    # Arm A: per-cell sensing
    a = Arr(N, seed); a.delta = a.r.uniform(-1.2, 1.2, N); a.mu = a.delta.copy()
    opt = SWCOptimizer(license_key=KEY, n=N, mode="regulation", target=[0.5] * N)
    trim = np.array(opt.start([0.0] * N)); etas = []; hit = None
    for t in range(60):
        a.drift()
        e = a.delta + trim * 0  # placeholder
        e = a.delta - (-trim)   # error = delta + trim? monitor uses trim+delta
        et = float(np.abs(np.exp(1j * (trim + a.delta)).mean()) ** 2)
        etas.append(et)
        if hit is None and et >= 0.95: hit = t + 1
        trim = np.array(opt.step(a.mon(trim).tolist()))
    opt.end()
    out["A"] = {"eta_end": round(etas[-1], 4), "eta_med40": round(float(np.median(etas[40:])), 4),
                "hit95": hit}
    # Arm B: scalar RSSI + SPSA, matched total measurements (60 reads = 30 updates)
    b = Arr(N, seed); b.delta = b.r.uniform(-1.2, 1.2, N); b.mu = b.delta.copy()
    rng = np.random.default_rng(seed * 17 + 9)
    ph = np.zeros(N); a0, c0 = 0.3, 0.15; etaB = []
    for k in range(30):
        b.drift()
        dv = rng.choice([-1.0, 1.0], N)
        e1 = float(np.abs(np.exp(1j * (ph + c0 * dv + b.delta)).mean()) ** 2) + rng.normal(0, 0.01)
        e2 = float(np.abs(np.exp(1j * (ph - c0 * dv + b.delta)).mean()) ** 2) + rng.normal(0, 0.01)
        etaB.append(float(np.abs(np.exp(1j * (ph + b.delta)).mean()) ** 2))
        ph = ph + a0 * (e1 - e2) / (2 * c0) * dv
    out["B"] = {"eta_end": round(etaB[-1], 4), "eta_max": round(float(np.max(etaB)), 4)}
    return out

if __name__ == "__main__":
    mode = sys.argv[1]
    fn = "jornet_results.json"
    res = json.load(open(fn)) if os.path.exists(fn) else {}
    if mode == "e1":
        N = int(sys.argv[2]); res.setdefault("e1", {})
        pf = preflight(N, 0)
        runs = [run_e1(N, s) for s in (0, 1)]
        res["e1"][str(N)] = {"preflight": pf, "rt": runs}
        print(f"N={N} PF={pf}")
        for s, r in enumerate(runs):
            print(f"  seed {s}: gain_med={r['g_med']}dB point_med={r['p_med']}bw "
                  f"gain_max={r['g_max']}dB lock@{r['lock']}", flush=True)
    else:
        res["e2"] = [run_e2(s) for s in (0, 1)]
        for s, r in enumerate(res["e2"]):
            print(f"  seed {s}: A eta_end={r['A']['eta_end']} med40={r['A']['eta_med40']} "
                  f"hit95@{r['A']['hit95']} | B eta_end={r['B']['eta_end']} max={r['B']['eta_max']}", flush=True)
    tmp = fn + ".tmp"; json.dump(res, open(tmp, "w"), indent=2); os.replace(tmp, fn)
