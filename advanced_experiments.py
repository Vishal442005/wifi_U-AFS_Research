#!/usr/bin/env python3
"""
Advanced experiments to elevate U-AFS research to top-tier venue standard:
1. Urgency Horizon Sensitivity Analysis (sweep Hu in [2.5, 5, 10, 15, 20, 30] ms)
2. Energy Efficiency & Retry Overhead Analysis across all 8 policies
3. Generate publication-ready figures and summary CSVs
"""

import json
import math
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from schedulers import POLICY_NAMES, SchedulerConfig
from simulator import ModelConfig, make_workload, simulate, jain, percentile

OUTPUT_DIR = Path(__file__).resolve().parent / "advanced_results"
OUTPUT_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Urgency Horizon Sensitivity Sweep
# ---------------------------------------------------------------------------
def run_urgency_horizon_sweep(seeds=5, duration_s=5.0):
    print("=== Running Urgency Horizon Sensitivity Sweep ===")
    horizons_ms = [2.5, 5.0, 10.0, 15.0, 20.0, 30.0]
    results = []

    model = ModelConfig(
        duration_s=duration_s,
        stations=12,
        background_mbps=18.0,
        deadline_s=0.025,
    )

    for h_ms in horizons_ms:
        sched = SchedulerConfig(
            stations=model.stations,
            urgency_horizon_s=h_ms / 1000.0,
            background_share=0.20,
            fairness_weight=0.25,
            quantum_s=0.001,
        )
        
        miss_list = []
        p99_list = []
        bg_goodput_list = []
        jain_list = []

        for s in range(1001, 1001 + seeds):
            wl = make_workload(model, s)
            res = simulate(wl, "proposed", sched)
            miss_list.append(res["rt_miss_fraction"])
            p99_list.append(res["rt_p99_ms"])
            bg_goodput_list.append(res["bg_goodput_mbps"])
            jain_list.append(res["service_jain"])

        results.append({
            "urgency_horizon_ms": h_ms,
            "rt_miss_mean": float(np.mean(miss_list)),
            "rt_miss_std": float(np.std(miss_list)),
            "rt_p99_ms_mean": float(np.mean(p99_list)),
            "rt_p99_ms_std": float(np.std(p99_list)),
            "bg_goodput_mbps_mean": float(np.mean(bg_goodput_list)),
            "bg_goodput_mbps_std": float(np.std(bg_goodput_list)),
            "service_jain_mean": float(np.mean(jain_list)),
            "service_jain_std": float(np.std(jain_list)),
        })
        print(f"  Hu = {h_ms:4.1f} ms -> Miss={np.mean(miss_list):.4f}, BG Goodput={np.mean(bg_goodput_list):.2f} Mbps, Jain={np.mean(jain_list):.4f}")

    df = pd.DataFrame(results)
    df.to_csv(OUTPUT_DIR / "urgency_horizon_sweep.csv", index=False)

    # Plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    
    # Left: Miss rate and P99 delay
    ax1.errorbar(df["urgency_horizon_ms"], df["rt_miss_mean"] * 100, 
                 yerr=df["rt_miss_std"] * 100, fmt="o-", color="#0072B2", 
                 linewidth=2, capsize=4, label="RT Deadline Miss (%)")
    ax1.set_xlabel("Urgency Horizon $H_u$ (ms)", fontsize=10)
    ax1.set_ylabel("RT Deadline Miss (%)", color="#0072B2", fontsize=10)
    ax1.tick_params(axis="y", labelcolor="#0072B2")
    ax1.grid(True, linestyle="--", alpha=0.5)

    ax1_twin = ax1.twinx()
    ax1_twin.plot(df["urgency_horizon_ms"], df["rt_p99_ms_mean"], "s--", 
                  color="#D55E00", linewidth=1.5, label="RT P99 Delay (ms)")
    ax1_twin.set_ylabel("RT P99 Delay (ms)", color="#D55E00", fontsize=10)
    ax1_twin.tick_params(axis="y", labelcolor="#D55E00")
    ax1.set_title("RT Reliability vs Urgency Horizon", fontsize=11)

    # Right: Background Goodput & Fairness
    ax2.errorbar(df["urgency_horizon_ms"], df["bg_goodput_mbps_mean"], 
                 yerr=df["bg_goodput_mbps_std"], fmt="s-", color="#009E73", 
                 linewidth=2, capsize=4, label="BG Goodput (Mbps)")
    ax2.set_xlabel("Urgency Horizon $H_u$ (ms)", fontsize=10)
    ax2.set_ylabel("BG Goodput (Mbps)", color="#009E73", fontsize=10)
    ax2.tick_params(axis="y", labelcolor="#009E73")
    ax2.grid(True, linestyle="--", alpha=0.5)

    ax2_twin = ax2.twinx()
    ax2_twin.plot(df["urgency_horizon_ms"], df["service_jain_mean"], "d--", 
                  color="#CC79A7", linewidth=1.5, label="Service Jain Index")
    ax2_twin.set_ylabel("Service Jain Index", color="#CC79A7", fontsize=10)
    ax2_twin.tick_params(axis="y", labelcolor="#CC79A7")
    ax2.set_title("BG Goodput & Fairness vs Urgency Horizon", fontsize=11)

    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "urgency_horizon_tradeoff.png", dpi=250)
    fig.savefig(OUTPUT_DIR / "urgency_horizon_tradeoff.pdf")
    plt.close(fig)
    print("  Saved urgency_horizon_tradeoff.png")
    return df

# ---------------------------------------------------------------------------
# 2. Energy Efficiency & Retry Overhead Analysis across All Policies
# ---------------------------------------------------------------------------
def run_energy_retry_analysis(seeds=5, duration_s=5.0):
    print("\n=== Running Energy & Retry Analysis across Policies ===")
    policies = list(POLICY_NAMES)
    
    model = ModelConfig(
        duration_s=duration_s,
        stations=12,
        background_mbps=18.0,
        deadline_s=0.025,
    )
    sched = SchedulerConfig(stations=model.stations)

    results = []

    for pol in policies:
        attempts_list = []
        rt_drop_list = []
        energy_eff_list = [] # Delivered payload bits / transmission attempt
        miss_list = []

        for s in range(1001, 1001 + seeds):
            wl = make_workload(model, s)
            res = simulate(wl, pol, sched)
            
            # Extract metrics
            mean_att = res.get("mean_attempts", 1.0)
            rt_gen = res.get("rt_generated", 1)
            rt_drop = res.get("rt_retry_failed", 0) / rt_gen if rt_gen else 0.0
            
            # Total delivered bytes
            rt_deliv_bytes = (rt_gen - res.get("rt_expired", 0) - res.get("rt_overflow", 0) - res.get("rt_retry_failed", 0) - res.get("rt_outstanding", 0)) * model.rt_bytes
            bg_deliv_bytes = res.get("bg_delivered", 0) * model.bg_bytes
            total_deliv_bits = (rt_deliv_bytes + bg_deliv_bytes) * 8
            
            # Total transmission attempts = completed_tx * mean_attempts
            # Higher bits per attempt = higher energy efficiency (less wasted RF energy)
            completed_tx = res.get("rt_delivered", 0) + res.get("bg_delivered", 0) + res.get("rt_retry_failed", 0) + res.get("bg_retry_failed", 0)
            total_attempts = completed_tx * mean_att if completed_tx else 1
            eff_kbit = (total_deliv_bits / total_attempts) / 1000.0 if total_attempts > 0 else 0

            attempts_list.append(mean_att)
            rt_drop_list.append(rt_drop)
            energy_eff_list.append(eff_kbit)
            miss_list.append(res["rt_miss_fraction"])

        results.append({
            "policy": pol,
            "mean_attempts": float(np.mean(attempts_list)),
            "mean_attempts_std": float(np.std(attempts_list)),
            "rt_retry_drop_pct": float(np.mean(rt_drop_list) * 100),
            "energy_eff_kbit_per_attempt": float(np.mean(energy_eff_list)),
            "energy_eff_std": float(np.std(energy_eff_list)),
            "rt_miss_pct": float(np.mean(miss_list) * 100),
        })
        print(f"  {pol:18s} -> Attempts={np.mean(attempts_list):.2f}, RetryDrop={np.mean(rt_drop_list)*100:.2f}%, Eff={np.mean(energy_eff_list):.2f} kbit/att")

    df = pd.DataFrame(results)
    df.to_csv(OUTPUT_DIR / "energy_retry_analysis.csv", index=False)

    # Plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))
    
    clean_names = [p.replace("_", "\n") for p in df["policy"]]
    colors = ["#E69F00", "#D55E00", "#009E73", "#0072B2", "#56B4E9", "#CC79A7", "#777777", "#F0E442"]

    # Left: Mean attempts per transmission
    bars1 = ax1.bar(clean_names, df["mean_attempts"], color=colors, edgecolor="black", linewidth=0.6)
    ax1.set_ylabel("Mean Attempts per TX (PHY Overheads)", fontsize=9)
    ax1.set_title("Transmission Retries & Contention Overhead", fontsize=10)
    ax1.tick_params(axis="x", labelsize=8)
    ax1.grid(axis="y", linestyle="--", alpha=0.5)

    # Right: Energy Efficiency (kbit / attempt)
    bars2 = ax2.bar(clean_names, df["energy_eff_kbit_per_attempt"], color=colors, edgecolor="black", linewidth=0.6)
    ax2.set_ylabel("Payload Efficiency (kbit delivered / attempt)", fontsize=9)
    ax2.set_title("Energy Efficiency: Delivered Bits per RF Transmission", fontsize=10)
    ax2.tick_params(axis="x", labelsize=8)
    ax2.grid(axis="y", linestyle="--", alpha=0.5)

    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "energy_retry_comparison.png", dpi=250)
    fig.savefig(OUTPUT_DIR / "energy_retry_comparison.pdf")
    plt.close(fig)
    print("  Saved energy_retry_comparison.png")
    return df

if __name__ == "__main__":
    run_urgency_horizon_sweep()
    run_energy_retry_analysis()
    print("All advanced experiments completed successfully.")
