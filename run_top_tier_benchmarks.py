#!/usr/bin/env python3
"""
Top-Tier Research Benchmark Suite:
1. WFQ (Weighted Fair Queueing) Evaluation: Head-to-head comparison of U-AFS against WFQ, EDF, DRR, RR, and EDCA.
2. Realistic VBR Multimedia Video Workload Evaluation: Testing all policies under H.264/WebRTC VBR video traces with I-frame bursts.
3. SPSA-Tuned U-AFS Evaluation: Verifying the performance gains of the tuned parameters against all baselines.
4. Generates publication-ready CSVs and multi-panel figures.
"""

import math
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from schedulers import SchedulerConfig, POLICY_NAMES
from simulator import ModelConfig, make_workload, simulate

OUT_DIR = Path(__file__).resolve().parent / "advanced_results"
OUT_DIR.mkdir(exist_ok=True)

POLICIES = ["round_robin", "edf", "service_drr", "edca", "wfq", "proposed"]
POLICY_LABELS = {
    "round_robin": "Round Robin",
    "edf": "EDF",
    "service_drr": "Service-DRR",
    "edca": "802.11e EDCA",
    "wfq": "WFQ (PGPS)",
    "proposed": "U-AFS (Default)",
    "proposed_tuned": "U-AFS (SPSA-Tuned)",
}

def run_suite(rt_vbr=False, seeds=10, duration_s=10.0):
    mode_name = "VBR Video" if rt_vbr else "Standard CBR"
    print(f"\n=== Running {mode_name} Benchmark Suite ({seeds} seeds, {duration_s}s) ===")
    
    cfg = ModelConfig(
        duration_s=duration_s,
        stations=12,
        background_mbps=18.0,
        deadline_s=0.025,
        rt_vbr=rt_vbr,
    )
    
    sched_default = SchedulerConfig(stations=12)
    sched_tuned = SchedulerConfig(
        stations=12,
        urgency_horizon_s=0.0073615,
        quantum_s=0.0018988,
        fairness_weight=0.24778,
        background_share=0.19395
    )

    results = []

    # Run standard policies
    for pol in POLICIES:
        misses, jains, goodputs, p99s = [], [], [], []
        for s in range(1001, 1001 + seeds):
            wl = make_workload(cfg, s)
            res = simulate(wl, pol, sched_default)
            misses.append(res["rt_miss_fraction"])
            jains.append(res["service_jain"])
            goodputs.append(res["bg_goodput_mbps"])
            p99s.append(res["rt_p99_ms"])

        results.append({
            "traffic_mode": mode_name,
            "policy": pol,
            "policy_label": POLICY_LABELS[pol],
            "rt_miss_mean": float(np.mean(misses)),
            "rt_miss_std": float(np.std(misses)),
            "service_jain_mean": float(np.mean(jains)),
            "service_jain_std": float(np.std(jains)),
            "bg_goodput_mean": float(np.mean(goodputs)),
            "bg_goodput_std": float(np.std(goodputs)),
            "rt_p99_mean": float(np.mean(p99s)),
            "rt_p99_std": float(np.std(p99s)),
        })
        print(f"  {POLICY_LABELS[pol]:18s} -> Miss={np.mean(misses)*100:5.2f}%, Jain={np.mean(jains):.4f}, BG={np.mean(goodputs):5.2f} Mbps, P99={np.mean(p99s):5.2f} ms")

    # Run SPSA-Tuned U-AFS
    misses, jains, goodputs, p99s = [], [], [], []
    for s in range(1001, 1001 + seeds):
        wl = make_workload(cfg, s)
        res = simulate(wl, "proposed", sched_tuned)
        misses.append(res["rt_miss_fraction"])
        jains.append(res["service_jain"])
        goodputs.append(res["bg_goodput_mbps"])
        p99s.append(res["rt_p99_ms"])

    results.append({
        "traffic_mode": mode_name,
        "policy": "proposed_tuned",
        "policy_label": POLICY_LABELS["proposed_tuned"],
        "rt_miss_mean": float(np.mean(misses)),
        "rt_miss_std": float(np.std(misses)),
        "service_jain_mean": float(np.mean(jains)),
        "service_jain_std": float(np.std(jains)),
        "bg_goodput_mean": float(np.mean(goodputs)),
        "bg_goodput_std": float(np.std(goodputs)),
        "rt_p99_mean": float(np.mean(p99s)),
        "rt_p99_std": float(np.std(p99s)),
    })
    print(f"  {POLICY_LABELS['proposed_tuned']:18s} -> Miss={np.mean(misses)*100:5.2f}%, Jain={np.mean(jains):.4f}, BG={np.mean(goodputs):5.2f} Mbps, P99={np.mean(p99s):5.2f} ms")

    return results

def main():
    res_cbr = run_suite(rt_vbr=False, seeds=10, duration_s=10.0)
    res_vbr = run_suite(rt_vbr=True, seeds=10, duration_s=10.0)

    df = pd.DataFrame(res_cbr + res_vbr)
    csv_path = OUT_DIR / "wfq_and_vbr_comprehensive_benchmark.csv"
    df.to_csv(csv_path, index=False)
    print(f"\nSaved comprehensive benchmark data to: {csv_path}")

    # Plot Comparison
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    
    # 1. RT Miss Fraction (CBR vs VBR)
    ax = axes[0, 0]
    pols = [POLICY_LABELS[p] for p in POLICIES] + [POLICY_LABELS["proposed_tuned"]]
    clean_pols = [p.replace(" ", "\n") for p in pols]
    
    cbr_miss = df[df["traffic_mode"] == "Standard CBR"]["rt_miss_mean"] * 100
    vbr_miss = df[df["traffic_mode"] == "VBR Video"]["rt_miss_mean"] * 100
    x = np.arange(len(pols))
    w = 0.35
    ax.bar(x - w/2, cbr_miss, w, label="CBR Traffic", color="#0072B2", edgecolor="black", linewidth=0.5)
    ax.bar(x + w/2, vbr_miss, w, label="VBR Video (I/P Bursts)", color="#D55E00", edgecolor="black", linewidth=0.5)
    ax.set_xticks(x)
    ax.set_xticklabels(clean_pols, fontsize=7.5)
    ax.set_ylabel("RT Deadline Miss (%)", fontsize=9)
    ax.set_title("RT Deadline Miss: CBR vs. VBR Video Traffic", fontsize=10)
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    ax.legend(fontsize=8)

    # 2. Service Jain Fairness
    ax = axes[0, 1]
    cbr_jain = df[df["traffic_mode"] == "Standard CBR"]["service_jain_mean"]
    vbr_jain = df[df["traffic_mode"] == "VBR Video"]["service_jain_mean"]
    ax.bar(x - w/2, cbr_jain, w, label="CBR Traffic", color="#009E73", edgecolor="black", linewidth=0.5)
    ax.bar(x + w/2, vbr_jain, w, label="VBR Video", color="#CC79A7", edgecolor="black", linewidth=0.5)
    ax.set_xticks(x)
    ax.set_xticklabels(clean_pols, fontsize=7.5)
    ax.set_ylabel("Service-Time Jain Index", fontsize=9)
    ax.set_title("Station Fairness: Preserved Across Workloads", fontsize=10)
    ax.set_ylim(0.7, 1.02)
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    ax.legend(fontsize=8)

    # 3. Background Goodput
    ax = axes[1, 0]
    cbr_bg = df[df["traffic_mode"] == "Standard CBR"]["bg_goodput_mean"]
    vbr_bg = df[df["traffic_mode"] == "VBR Video"]["bg_goodput_mean"]
    ax.bar(x - w/2, cbr_bg, w, label="CBR Traffic", color="#56B4E9", edgecolor="black", linewidth=0.5)
    ax.bar(x + w/2, vbr_bg, w, label="VBR Video", color="#E69F00", edgecolor="black", linewidth=0.5)
    ax.set_xticks(x)
    ax.set_xticklabels(clean_pols, fontsize=7.5)
    ax.set_ylabel("Background Goodput (Mbps)", fontsize=9)
    ax.set_title("Best-Effort Background Airtime Protection", fontsize=10)
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    ax.legend(fontsize=8)

    # 4. Tail Latency (P99 Delay ms)
    ax = axes[1, 1]
    cbr_p99 = df[df["traffic_mode"] == "Standard CBR"]["rt_p99_mean"]
    vbr_p99 = df[df["traffic_mode"] == "VBR Video"]["rt_p99_mean"]
    ax.bar(x - w/2, cbr_p99, w, label="CBR Traffic", color="#777777", edgecolor="black", linewidth=0.5)
    ax.bar(x + w/2, vbr_p99, w, label="VBR Video", color="#F0E442", edgecolor="black", linewidth=0.5)
    ax.set_xticks(x)
    ax.set_xticklabels(clean_pols, fontsize=7.5)
    ax.set_ylabel("RT Delivered P99 Delay (ms)", fontsize=9)
    ax.set_title("Tail Delay Under Multimedia Load", fontsize=10)
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    ax.legend(fontsize=8)

    fig.tight_layout()
    fig.savefig(OUT_DIR / "wfq_and_vbr_comparison.png", dpi=250)
    fig.savefig(OUT_DIR / "wfq_and_vbr_comparison.pdf")
    plt.close(fig)
    print("  Saved wfq_and_vbr_comparison.png")

if __name__ == "__main__":
    main()
