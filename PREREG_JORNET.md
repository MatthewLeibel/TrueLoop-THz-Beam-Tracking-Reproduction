# Pre-registration: THz UM-MIMO tracking + RIS instrument boundary

Date: 2026-07-25
Operator: Claude (venv tl-env, swc-runtime 0.4.1, corrected beam metric)
Key: YOUR-EVAL-KEY

## E1: Mobile-beam hold at ultra-massive element counts
Plant: linear half-wave array, N elements, per-element BIST monitor
m_i = 0.5 + 0.5 sin(trim_i + delta_i) + N(0, 0.004). Drift: OU per element,
reversion 0.02, innovation 0.02 rad/cycle (zero-mean thermal class; the
sustained-ramp boundary from PREREG_THZ is cited, not retested here).
Mobility: commanded steering u_s(t) sweeps linearly from -0.30 to +0.30
over 120 cycles (continuous user motion), applied via feed-forward
superposition each cycle; the regulated error channel never sees the
command. Beam metrics on the corrected fine-grid (64 pts/beamwidth).
N in {1024, 4096}. Seeds {0, 1}. One parallel read per cycle.
 TJ-H1 Preflight P1-P3 passes at both N.
 TJ-H2 Median gain loss <= 0.2 dB AND median pointing error <= 0.1
       beamwidth over cycles 10-119, at both N, while the beam sweeps.
 TJ-H3 Lock (pointing <= 0.1 bw and gain <= 0.3 dB) within 8 cycles at
       both N, spread <= 3.
 TJ-H4 FD structural: N+1 reads per update vs 120 total; zero updates.

## E2: The instrument boundary, RIS language
Plant: N = 1024 phase cells, per-cell phase error e_i, OU drift as above.
Beamforming efficiency eta = |sum exp(j e_i)|^2 / N^2.
Arm A (sensing RIS): per-cell monitor m_i = 0.5 + 0.5 sin(e_i) + noise;
runtime, one parallel read per cycle. 60 cycles.
Arm B (passive RIS, deployed practice): ONLY the scalar received power
eta_hat = eta + N(0, 0.01) is observable. SPSA on the 1024 phases from the
scalar, 2 measurements per update, gains a0 = 0.3, c0 = 0.15, matched
TOTAL measurement count to arm A (60 scalar reads = 30 updates).
Initial phases U(-1.2, 1.2) both arms.
 TJ-H5 Arm A reaches eta >= 0.95 within 10 cycles and holds through 60.
 TJ-H6 PREDICTED (Theorem 2 made visible): arm B final eta <= 0.2 at
       N = 1024 under the matched budget. A pass of arm B would
       CONTRADICT the scalar alignment ceiling and be reported as an
       anomaly against our own theory.

## Reporting
All outcomes as they land; no revision after hashing. SIMULATED tier.
