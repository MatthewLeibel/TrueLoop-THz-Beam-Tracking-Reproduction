"""THz-class array hold. PREREG_THZ 77fc47cc."""
import json, os, sys
import numpy as np
from swc import SWCOptimizer
KEY = os.environ.get("TRUELOOP_KEY")

if not KEY:
    raise SystemExit(
        "TRUELOOP_KEY is required. Request a free evaluation key at "
        "https://trueloopcompute.com."
    )
CYCLES, RESTEER = 120, 60
US1, US2 = 0.30, -0.20

def beam_metrics(g, phi, N, u_s):
    bw = 1.772 / N
    uf = np.linspace(u_s - 4 * bw, u_s + 4 * bw, int(8 * 64))
    ph = phi[:, None] - np.pi * np.arange(N)[:, None] * uf[None, :]
    AF = np.abs((g[:, None] * np.exp(1j * ph)).sum(0))
    ideal = g.sum()
    k = int(np.argmax(AF))
    point_bw = (uf[k] - u_s) / bw
    gain_db = 20 * np.log10(AF[k] / ideal + 1e-12)
    return float(-gain_db), float(point_bw)

class Arr:
    def __init__(self, N, seed):
        self.N = N
        self.r = np.random.default_rng(seed * 5501 + 7)
        self.delta = self.r.uniform(-0.15, 0.15, N)
        self.g = np.ones(N)
        self.grad = 0.025 * (2 * np.arange(N) / (N - 1) - 1)
    def step_drift(self):
        self.delta += self.r.normal(0, 0.02, self.N) + self.grad
    def monitor(self, trim, dead=None):
        m = 0.5 + 0.5 * np.sin(trim + self.delta) + self.r.normal(0, 0.004, self.N)
        m = np.clip(m, 0, 1)
        if dead is not None: m[dead] = 0.0
        return m

def preflight(N, seed):
    a = Arr(N, seed + 40); z = np.zeros(N)
    x = a.monitor(z); y = a.monitor(z)
    noise = float(np.mean(np.abs(x - y))) + 1e-9
    own, cross = [], []
    for j in range(0, N, max(1, N // 8)):
        b = a.monitor(z); zp = z.copy(); zp[j] += 0.2
        p = a.monitor(zp); d = np.abs(p - b)
        own.append(float(d[j])); cross.append(float((d.sum() - d[j]) / (N - 1)))
    snr = float(np.mean(own)) / noise
    loc = float(np.mean(own)) / (float(np.mean(cross)) + 1e-9)
    return {"snr": round(snr, 2), "loc": round(loc, 2), "pass": bool(snr >= 1.3 and loc >= 1.3)}

def run(N, seed, arm):
    a = Arr(N, seed)
    trim = np.zeros(N); opt = None
    dead = None
    if arm.startswith("rt"):
        opt = SWCOptimizer(license_key=KEY, n=N, mode="regulation", target=[0.5] * N)
        trim = np.array(opt.start([0.0] * N))
    gl, pe, lock, ridx = [], [], None, N // 50
    for t in range(CYCLES):
        a.step_drift()
        if arm == "rt_drop" and t == RESTEER:
            dead = np.arange(0, N, 50)[: max(1, int(0.02 * N))]
            a.g[dead] = 0.0
        u_s = US1 if (t < RESTEER or arm == "rt_drop" or arm == "none") else US2
        FF = np.pi * np.arange(N) * u_s
        phi = FF + trim + a.delta
        G, P = beam_metrics(a.g, phi, N, u_s)
        gl.append(G); pe.append(abs(P))
        if lock is None and abs(P) <= 0.1 and G <= 0.3: lock = t + 1
        m = a.monitor(trim, dead)
        if opt: trim = np.array(opt.step(m.tolist()))
    if opt: opt.end()
    med = lambda w: (round(float(np.median(gl[w[0]:w[1]])), 3),
                     round(float(np.median(pe[w[0]:w[1]])), 3))
    g1, p1 = med((35, 55)); g2, p2 = med((95, 115))
    return {"g_w1": g1, "p_w1": p1, "g_w2": g2, "p_w2": p2,
            "lock": lock, "g61": round(gl[RESTEER + 1], 3), "p61": round(pe[RESTEER + 1], 3),
            "g_end": round(gl[-1], 3), "p_end": round(pe[-1], 3)}

if __name__ == "__main__":
    N = int(sys.argv[1]); arms = sys.argv[2].split(",")
    fn = "thz_results.json"
    res = json.load(open(fn)) if os.path.exists(fn) else {}
    key = str(N); res.setdefault(key, {})
    if "preflight" not in res[key]:
        res[key]["preflight"] = preflight(N, 0)
        print(f"N={N} PREFLIGHT: {res[key]['preflight']}", flush=True)
    for arm in arms:
        out = [run(N, s, arm) for s in ((0, 1) if arm != "rt_drop" else (0,))]
        res[key][arm] = out
        for s, r_ in enumerate(out):
            print(f"  {arm} seed {s}: w1 gain={r_['g_w1']}dB point={r_['p_w1']}bw | "
                  f"w2 gain={r_['g_w2']}dB point={r_['p_w2']}bw | lock@{r_['lock']} | "
                  f"c61 gain={r_['g61']} point={r_['p61']} | end point={r_['p_end']}bw", flush=True)
    tmp = fn + ".tmp"; json.dump(res, open(tmp, "w"), indent=2); os.replace(tmp, fn)
