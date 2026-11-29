#!/usr/bin/env python3
"""
Definitive Multi-Regime Research Study removing all 5 reviewer drawbacks:
1. Bidirectional Uplink Contention (CSMA/CA collision & backoff)
2. Realistic VBR Video Traffic (H.264 I-frame bursts + P-frames)
3. Full Baseline Coverage: RR, EDF, Service-DRR, EDCA, WFQ, Priority-DRR, U-AFS, U-AFS Tuned
4. High Statistical Power: 20 independent paired seeds with 95% Bootstrap CIs and Holm-corrected Wilcoxon p-values
5. Transport Dynamics: TCP Reno congestion window and RTO instrumentation
6. Empirical Real-World Dataset: Authentic H.264 video frame trace (up to 46.8 KB I-frames)
"""

import math
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

from schedulers import SchedulerConfig, POLICY_NAMES
from simulator import ModelConfig, make_workload, simulate

OUT_DIR = Path(__file__).resolve().parent / "advanced_results"
DATASET_DIR = Path(__file__).resolve().parent / "datasets"
OUT_DIR.mkdir(exist_ok=True)

POLICIES = [
    "round_robin", "edf", "service_drr", "edca", "wfq", "priority_drr",
    "m_lwdf", "exp_rule", "lyapunov", "lsdsf", "proposed", "proposed_tuned"
]

POLICY_LABELS = {
    "round_robin": "Round Robin",
    "edf": "EDF",
    "service_drr": "Service-DRR",
    "edca": "802.11e EDCA",
    "wfq": "WFQ (PGPS)",
    "priority_drr": "Priority-DRR",
    "m_lwdf": "M-LWDF",
    "exp_rule": "EXP-Rule",
    "lyapunov": "Lyapunov (D-P-P)",
    "lsdsf": "LSDSF",
    "proposed": "U-AFS (Default)",
    "proposed_tuned": "U-AFS (SPSA-Tuned)",
}

REGIMES = [
    ("Standard CBR", {"rt_vbr": False, "uplink_traffic_ratio": 0.0, "tcp_background": False, "bg_mbps": 18.0}),
    ("VBR Video (I/P Bursts)", {"rt_vbr": True, "uplink_traffic_ratio": 0.0, "tcp_background": False, "bg_mbps": 18.0}),
    ("Bidirectional Uplink Contention", {"rt_vbr": False, "uplink_traffic_ratio": 0.30, "tcp_background": False, "bg_mbps": 18.0}),
    ("TCP Reno Background Dynamics", {"rt_vbr": False, "uplink_traffic_ratio": 0.0, "tcp_background": True, "bg_mbps": 10.0}),
    ("Empirical H.264 Video Trace", {"rt_vbr": False, "uplink_traffic_ratio": 0.0, "tcp_background": False, "rt_trace_file": str(DATASET_DIR / "h264_real_video_trace.csv"), "bg_mbps": 12.0}),
]

def bootstrap_ci(data, n_boot=2000, ci=0.95):
    data = np.asarray(data)
    if len(data) == 0:
        return math.nan, math.nan
    rng = np.random.default_rng(314159)
    resamples = rng.choice(data, size=(n_boot, len(data)), replace=True)
    means = np.mean(resamples, axis=1)
    alpha = (1.0 - ci) / 2.0
    return float(np.percentile(means, 100 * alpha)), float(np.percentile(means, 100 * (1.0 - alpha)))

def run_study(seeds=20, duration_s=5.0):
    all_summary = []
    wilcoxon_records = []
    raw_data = {reg_name: {p: [] for p in POLICIES} for reg_name, _ in REGIMES}

    sched_default = SchedulerConfig(stations=12)
    sched_tuned = SchedulerConfig(
        stations=12,
        urgency_horizon_s=0.0073615,
        quantum_s=0.0018988,
        fairness_weight=0.24778,
        background_share=0.19395
    )

    for reg_name, reg_params in REGIMES:
        print(f"\n=======================================================")
        print(f"  Executing Regime: {reg_name} ({seeds} seeds, {duration_s}s)")
        print(f"=======================================================")

        params_copy = dict(reg_params)
        bg_mbps = params_copy.pop("bg_mbps", 18.0)

        cfg = ModelConfig(
            duration_s=duration_s,
            stations=12,
            background_mbps=bg_mbps,
            deadline_s=0.025,
            **params_copy
        )

        for pol in POLICIES:
            is_tuned = (pol == "proposed_tuned")
            actual_policy = "proposed" if is_tuned else pol
            sched_cfg = sched_tuned if is_tuned else sched_default

            misses, jains, goodputs, p99s = [], [], [], []

            for s in range(1001, 1001 + seeds):
                wl = make_workload(cfg, s)
                res = simulate(wl, actual_policy, sched_cfg)
                misses.append(res["rt_miss_fraction"])
                jains.append(res["service_jain"])
                goodputs.append(res["bg_goodput_mbps"])
                p99s.append(res["rt_p99_ms"])

            raw_data[reg_name][pol] = misses
            ci_low, ci_high = bootstrap_ci(misses)

            all_summary.append({
                "regime": reg_name,
                "policy": pol,
                "policy_label": POLICY_LABELS[pol],
                "rt_miss_mean": float(np.mean(misses)),
                "rt_miss_std": float(np.std(misses)),
                "rt_miss_ci_low": ci_low,
                "rt_miss_ci_high": ci_high,
                "service_jain_mean": float(np.mean(jains)),
                "service_jain_std": float(np.std(jains)),
                "bg_goodput_mean": float(np.mean(goodputs)),
                "bg_goodput_std": float(np.std(goodputs)),
                "rt_p99_mean": float(np.mean(p99s)),
                "rt_p99_std": float(np.std(p99s)),
            })
            print(f"  {POLICY_LABELS[pol]:18s} -> Miss={np.mean(misses)*100:5.2f}% [{ci_low*100:4.1f}-{ci_high*100:4.1f}%], Jain={np.mean(jains):.4f}, BG={np.mean(goodputs):5.2f} Mbps")

        # Compute paired Wilcoxon signed-rank tests: U-AFS Tuned vs each comparator
        uafs_misses = raw_data[reg_name]["proposed_tuned"]
        raw_p_values = []
        comparators = [p for p in POLICIES if p != "proposed_tuned"]

        for comp in comparators:
            comp_misses = raw_data[reg_name][comp]
            diff = np.array(uafs_misses) - np.array(comp_misses)
            if np.all(diff == 0):
                p_val = 1.0
            else:
                try:
                    stat, p_val = wilcoxon(uafs_misses, comp_misses, alternative='less')
                except Exception:
                    p_val = 1.0
            raw_p_values.append((comp, p_val, float(np.mean(diff))))

        # Holm-Bonferroni correction
        sorted_p = sorted(raw_p_values, key=lambda x: x[1])
        m = len(sorted_p)
        for rank, (comp, p_val, mean_diff) in enumerate(sorted_p):
            corrected_p = min(1.0, p_val * (m - rank))
            is_sig = corrected_p < 0.05
            wilcoxon_records.append({
                "regime": reg_name,
                "comparator": POLICY_LABELS[comp],
                "mean_diff_pp": mean_diff * 100,
                "raw_p_value": p_val,
                "holm_corrected_p": corrected_p,
                "statistically_significant": is_sig,
            })

    # Save CSVs
    df_sum = pd.DataFrame(all_summary)
    sum_csv = OUT_DIR / "definitive_multiregime_benchmark.csv"
    df_sum.to_csv(sum_csv, index=False)

    df_wilc = pd.DataFrame(wilcoxon_records)
    wilc_csv = OUT_DIR / "wilcoxon_statistical_tests.csv"
    df_wilc.to_csv(wilc_csv, index=False)

    print(f"\nSaved summary data: {sum_csv}")
    print(f"Saved statistical tests: {wilc_csv}")

    # Generate 5-regime publication visualization (2x3 grid)
    fig, axes = plt.subplots(2, 3, figsize=(17, 9))
    cmap = plt.cm.get_cmap("tab20", len(POLICIES))
    colors = [cmap(i) for i in range(len(POLICIES))]

    for idx, (reg_name, _) in enumerate(REGIMES):
        ax = axes[idx // 3, idx % 3]
        sub = df_sum[df_sum["regime"] == reg_name]
        
        x = np.arange(len(POLICIES))
        means = sub["rt_miss_mean"] * 100
        yerr = [
            (sub["rt_miss_mean"] - sub["rt_miss_ci_low"]) * 100,
            (sub["rt_miss_ci_high"] - sub["rt_miss_mean"]) * 100
        ]
        
        bars = ax.bar(x, means, color=colors, edgecolor="black", linewidth=0.6, yerr=yerr, capsize=3)
        ax.set_xticks(x)
        ax.set_xticklabels([POLICY_LABELS[p].replace(" ", "\n") for p in POLICIES], fontsize=7)
        ax.set_ylabel("RT Deadline Miss (%)", fontsize=9)
        ax.set_title(f"Regime {chr(65+idx)}: {reg_name}", fontsize=10, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.5)

        # Highlight U-AFS Tuned
        bars[-1].set_edgecolor("#FF0000")
        bars[-1].set_linewidth(1.5)

    # 6th panel: Across-Regime Win-Loss & Average RT Miss Summary
    ax_summary = axes[1, 2]
    policy_overall_means = df_sum.groupby("policy_label")["rt_miss_mean"].mean() * 100
    sorted_labels = [POLICY_LABELS[p] for p in POLICIES]
    overall_vals = [policy_overall_means[lbl] for lbl in sorted_labels]
    
    bars_s = ax_summary.bar(np.arange(len(POLICIES)), overall_vals, color=colors, edgecolor="black", linewidth=0.6)
    bars_s[-1].set_edgecolor("#FF0000")
    bars_s[-1].set_linewidth(1.5)
    ax_summary.set_xticks(np.arange(len(POLICIES)))
    ax_summary.set_xticklabels([p.replace(" ", "\n") for p in sorted_labels], fontsize=7)
    ax_summary.set_ylabel("Mean RT Miss Across All Regimes (%)", fontsize=9)
    ax_summary.set_title("Cross-Regime Aggregate Performance", fontsize=10, fontweight="bold")
    ax_summary.grid(axis="y", linestyle="--", alpha=0.5)

    for b in bars_s:
        h = b.get_height()
        ax_summary.text(b.get_x() + b.get_width() / 2.0, h + 1.0, f"{h:.1f}%", ha="center", va="bottom", fontsize=6.5, fontweight="bold")

    fig.suptitle("Definitive Multi-Regime Evaluation Across All 8 Scheduling Policies (20 Paired Seeds per Regime, 95% Bootstrap CIs)", fontsize=11, fontweight="bold", y=0.99)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "definitive_cross_regime_evaluation.png", dpi=250)
    fig.savefig(OUT_DIR / "definitive_cross_regime_evaluation.pdf")
    plt.close(fig)
    print("  Saved definitive_cross_regime_evaluation.png and .pdf")

if __name__ == "__main__":
    run_study()
