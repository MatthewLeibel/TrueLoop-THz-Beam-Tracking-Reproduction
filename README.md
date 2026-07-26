# TrueLoop THz Beam-Tracking Reproduction

Reproduce mobile-beam hold for a simulated ultra-massive array and a separate
instrument-observability comparison against the live TrueLoop Compute endpoint.

At 1,024 and 4,096 elements, the per-element-monitor arm held median gain loss
to **0.009 dB** and median pointing error to **0.008 beamwidth**, locking in one
parallel acquisition in the banked campaign. In the separate 1,024-element
instrument test, per-cell sensing reached **0.9975–0.9977** coherent efficiency,
while a matched-budget scalar-RSSI SPSA arm ended at **0.5795–0.6006**.

## Two questions, kept separate

1. **Mobile-beam hold:** can a moving commanded beam remain aligned while
   per-element control offsets drift, when every element is observed in
   parallel?
2. **Instrument boundary:** under the same acquisition count, how does a
   directional per-element measurement compare with a single scalar RSSI
   measurement?

These are simulated array studies, not THz hardware measurements. The claimed
advantage is conditional on the instrument: a complete, sufficiently
directional per-element vector is available each cycle. See
[`PREREG_JORNET.md`](PREREG_JORNET.md).

## Reproduce

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install numpy
pip install ./swc_runtime

export TRUELOOP_KEY=EVAL-...
python jornet_test.py e1 1024
python jornet_test.py e1 4096
python jornet_test.py e2
```

The scripts update `jornet_results.json`; the banked record is included.
`thz_test.py` supplies the array metric implementation used by the campaign.

## License boundary

The plant, metrics, comparison arm, harness, and results are MIT licensed. The
TrueLoop runtime and update method are proprietary NEOTECH Inc. technology and
are not included or licensed here. See [`LICENSE`](LICENSE) and
[`NOTICE`](NOTICE).
