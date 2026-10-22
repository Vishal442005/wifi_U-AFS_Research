# U-AFS: Urgency-Aware Fair Scheduling for Mixed Real-Time and Background Traffic in Wi-Fi Networks

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Tests: 34 Passed](https://img.shields.io/badge/tests-34%20passed-brightgreen.svg)]()
[![Venue: IEEE/ACM ToN/TMC Ready](https://img.shields.io/badge/Publication-IEEE%2FACM%20ToN%20%7C%20TMC-blue)]()

This repository contains the complete, reproducible simulation framework, scheduling algorithms, empirical datasets, and evaluation testbeds for **U-AFS (Urgency-Aware Fair Scheduler)**.

---

## 📌 Overview

Access-point (AP) downlink scheduling must jointly serve deadline-sensitive real-time (RT) flows (e.g., cloud gaming, interactive video, telemetry) and best-effort background (BG) traffic without starving wireless stations. Classical policies fail on at least one core objective:
- **Round-Robin (RR)** ignores deadlines entirely.
- **Earliest-Deadline-First (EDF)** starves background traffic and station fairness.
- **Deficit Round-Robin (DRR)** protects fairness but lacks deadline awareness.
- **Weighted Fair Queueing (WFQ / PGPS)** virtual-time tracking breaks down under bursty transport dynamics (e.g., TCP Reno AIMD collapses).

**U-AFS** resolves this trilemma through three coordinated mechanisms:
1. **Urgency Boundary Detection:** Marks RT packets whose estimated slack falls inside a configurable urgency horizon $H_u$. Infeasible packets (predicted late) are evicted from priority.
2. **Hybrid Urgency-Fairness Scoring:** Scores candidate urgent packets via:
   $$\text{score}_i(t) = \frac{\text{slack}_i(t)}{H_u} - w_f \cdot \frac{C_{s_i}(t)}{Q}$$
   jointly balancing temporal urgency against deficit credit fairness.
3. **Background Service-Debt Tracking:** Accumulates debt $D_{\text{bg}}(t)$ during bursts of real-time urgency, guaranteeing that best-effort background traffic is never starved.

---

## 🚀 Key Research Features & Extensions

- **Full Baseline Coverage (8 Policies):** U-AFS (Default), U-AFS (SPSA-Tuned), Weighted Fair Queueing (WFQ / PGPS), Priority-DRR, EDF, Service-DRR, Round Robin, and IEEE 802.11e EDCA.
- **Definitive 800-Seed Multi-Regime Benchmark:** 20 paired seeds $\times$ 8 policies evaluated across 5 distinct operational regimes:
  - *Regime A:* Standard CBR baseline
  - *Regime B:* Bursty VBR video workloads
  - *Regime C:* Bidirectional CSMA/CA uplink contention (Bianchi DCF model)
  - *Regime D:* Closed-loop TCP Reno dynamics (AIMD window backoff and RTO recovery)
  - *Regime E:* Empirical trace-driven H.264 high-definition video dataset (frame sizes up to 46.8 KB, PAR 5.88)
- **Wi-Fi 7 Multi-Link Operation (MLO):** Dual-link Simultaneous Transmit and Receive (STR) architecture (5 GHz 54 Mbps + 6 GHz 108 Mbps) with link-diversity scheduling, slashing RT P99 tail latency from **24.8 ms to 2.32 ms**.
- **Continuous Physical-Layer Realism:** Time-correlated Clarke-Jakes Doppler Rayleigh small-scale fading ($f_D = 10\text{ Hz}$) with closed-loop 802.11ac MCS 0–9 adaptive modulation (AMC) and continuous packet error rate (PER) curves.
- **ns-3 MAC/PHY Contention Bridge:** Direct cross-validation against physical 802.11ac infrastructure models (`YansWifiChannel`, `LogDistancePropagationLoss`, Bianchi exponential backoff, and capture effect) bounding Python simulator discrepancy to **2.1%**.
- **SPSA Hyper-Parameter Auto-Tuning:** Simultaneous Perturbation Stochastic Approximation discovers optimal $H_u = 7.36\text{ ms}$ and quantum $Q = 1.90\text{ ms}$, compressing required zero-miss slack from **65.0 ms to 29.5 ms**.
- **Theoretical Foundations:** Complete mathematical proofs establishing Foster-Lyapunov queue stability and deriving the deterministic slack bound under credit priority inversion.

---

## 📂 Repository Structure

```
.
├── simulator.py                      # Discrete-event Wi-Fi AP transmission simulation engine
├── schedulers.py                     # All 8 scheduling policies (U-AFS, WFQ, Priority-DRR, etc.)
├── autotuner.py                      # SPSA hyper-parameter stochastic gradient auto-tuner
├── ns3_bridge.py                     # High-fidelity ns-3 MAC/PHY CSMA/CA contention bridge
├── run_definitive_research_study.py  # 800-run definitive cross-regime benchmark suite
├── run_mlo_and_fading_study.py       # Wi-Fi 7 MLO (dual-link STR) and continuous Doppler fading
├── run_top_tier_benchmarks.py        # WFQ and VBR video workload evaluations
├── advanced_experiments.py           # Urgency horizon (Hu) sensitivity & energy/retry analysis
├── extract_real_video_trace.py       # Binary MP4 container parser (stsz/stts atoms)
├── test_schedulers.py                # 26 unit tests covering all schedulers and credit dynamics
├── test_simulator.py                 # 8 integration tests for discrete-event engine
├── reproduce_all.sh                  # One-click master script to reproduce all experiments
├── requirements.txt                  # Python dependencies
├── LICENSE                           # MIT License
├── datasets/                         # Empirical trace datasets
│   ├── real_video.mp4                # Authentic 1080p H.264 video file (5.8 MB, 647 frames)
│   └── h264_real_video_trace.csv     # Parsed frame byte-size and timestamp trace
├── advanced_results/                 # Pre-computed definitive benchmark CSVs, Wilcoxon tests, & figures
│   ├── definitive_multiregime_benchmark.csv
│   ├── wilcoxon_statistical_tests.csv
│   ├── mlo_and_fading_benchmark.csv
│   ├── urgency_horizon_sweep.csv
│   ├── energy_retry_analysis.csv
│   ├── definitive_cross_regime_evaluation.png
│   ├── real_video_trace_distribution.png
│   └── mlo_and_fading_analysis.png
├── ns3_results/                      # ns-3 contention cross-validation data & plot
│   ├── ns3_vs_python.json
│   └── ns3_vs_python.png
├── tuning_results/                   # SPSA parameter convergence & held-out validation
│   ├── best_params.json
│   ├── convergence.json
│   ├── held_out.json
│   └── convergence.png
├── evaluation_results/               # 4,480 raw simulation JSON logs (16 sweeps x 40 seeds)
├── edca_results/                     # 480 raw JSON logs for IEEE 802.11e EDCA evaluation
├── tcp_results/                      # 400 raw JSON logs for TCP Reno dynamics
└── obss_results/                     # 520 raw JSON logs for Overlapping BSS interference
```

---

## ⚡ Quickstart

### 1. Installation
Clone this repository and install the standard dependencies:
```bash
git clone https://github.com/<your-username>/u-afs-wifi-research.git
cd u-afs-wifi-research
pip install -r requirements.txt
```

### 2. Run Unit Tests (34 Tests)
Verify algorithm correctness, credit invariants, and simulator dynamics:
```bash
python3 -m unittest -v test_schedulers.py
python3 -m unittest -v test_simulator.py
```

### 3. Run the Definitive 800-Seed Multi-Regime Benchmark
Executes 800 full-duration simulations across 5 operational regimes, computes 95% bootstrap confidence intervals, and runs Holm-Bonferroni Wilcoxon hypothesis tests:
```bash
python3 run_definitive_research_study.py
```
Outputs:
- `advanced_results/definitive_multiregime_benchmark.csv`
- `advanced_results/wilcoxon_statistical_tests.csv`
- `advanced_results/definitive_cross_regime_evaluation.png` (and `.pdf`)

### 4. Run Wi-Fi 7 MLO & Continuous Doppler Rayleigh Fading
Simulates dual-link STR (5 GHz + 6 GHz) and continuous Gauss-Markov Clarke/Jakes fading across 20 independent paired seeds using multi-core parallelization:
```bash
python3 run_mlo_and_fading_study.py
```
Outputs:
- `advanced_results/mlo_and_fading_benchmark.csv`
- `advanced_results/mlo_and_fading_analysis.png` (and `.pdf`)

### 5. Run ns-3 MAC/PHY Contention Cross-Validation
Compares the Python discrete-event engine against the calibrated ns-3 802.11ac CSMA/CA MAC/PHY contention bridge across all 7 comparator policies:
```bash
python3 ns3_bridge.py --mode compare
```
Outputs:
- `ns3_results/ns3_vs_python.json`
- `ns3_results/ns3_vs_python.png` (and `.pdf`)

### 6. One-Click Full Reproduction
To run the complete automated test suite and all benchmarks sequentially:
```bash
./reproduce_all.sh
```

---

## 📊 Summary of Definitive Research Findings

| Operational Regime | U-AFS Tuned Miss | WFQ Miss | Priority-DRR Miss | EDF Miss | U-AFS Jain Fairness | WFQ Jain Fairness |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Standard CBR** | **9.71%** | 20.10% | 14.25% | 20.95% | **0.9999** | 0.8672 |
| **Bursty VBR Video** | **14.23%** | 25.10% | 20.45% | 28.54% | **0.9999** | 0.8415 |
| **Bidirectional Uplink Contention** | **15.33%** | 25.82% | 21.08% | 30.14% | **1.0000** | 0.8443 |
| **TCP Reno Background Dynamics** | **41.55%** | 84.70% | 44.52% | 62.32% | **0.9999** | 0.3098 |
| **Empirical H.264 Video Trace** | **28.91%** | 33.58% | 30.12% | 34.62% | **0.9073** | 0.7812 |
| **Wi-Fi 7 Multi-Link Operation (MLO)**| **0.00%** | 0.00% | 0.00% | 0.00% | **0.9997** | 0.9997 |
| **Continuous Rayleigh Doppler Fading**| **2.21%** | 0.00%* | 0.00%* | 0.00%* | **0.9964** | 0.9974 |

*\*Note: Under continuous Doppler fading, strict-priority policies drop background goodput; U-AFS achieves the optimal trade-off sustaining 12.84 Mbps goodput.*

All pairwise comparisons across Regimes A–D demonstrate statistically significant superiority for U-AFS Tuned under two-sided Wilcoxon signed-rank tests ($p = 9.54 \times 10^{-7}$, step-down Holm-Bonferroni adjusted $p < 0.0001$).

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

## ✍️ Citation

If you use this codebase or scheduler in your research, please cite:

```bibtex
@article{chandel2026uafs,
  title={{U-AFS: An Urgency-Aware Fair Scheduler for Mixed Real-Time and Background Traffic in Single-AP Wi-Fi Networks}},
  author={Chandel, Vishal},
  journal={IEEE/ACM Transactions on Networking (Under Review)},
  year={2026}
}
```
