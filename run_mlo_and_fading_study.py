#!/usr/bin/env python3
"""
Advanced Research Extension:
1. IEEE 802.11be Multi-Link Operation (MLO) - Dual-Link STR Architecture.
2. Physical-Layer Realism: Continuous Doppler-Correlated Rayleigh Fading & AMC Rate Adaptation.
Benchmarked across all 8 policies with 20 independent paired seeds using multiprocessing.
"""

import math
from pathlib import Path
from multiprocessing import Pool
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from schedulers import SchedulerConfig, POLICY_NAMES, Candidate, Scheduler
from simulator import ModelConfig, make_workload

OUT_DIR = Path(__file__).resolve().parent / "advanced_results"
OUT_DIR.mkdir(exist_ok=True)

POLICIES = [
    "round_robin", "edf", "service_drr", "edca", "wfq", "priority_drr", "proposed", "proposed_tuned"
]

POLICY_LABELS = {
    "round_robin": "Round Robin",
    "edf": "EDF",
    "service_drr": "Service-DRR",
    "edca": "802.11e EDCA",
    "wfq": "WFQ (PGPS)",
    "priority_drr": "Priority-DRR",
    "proposed": "U-AFS (Default)",
    "proposed_tuned": "U-AFS (SPSA-Tuned)",
}

def simulate_mlo_dual_link(workload, policy, scheduler_config):
    """
    Simulate IEEE 802.11be Multi-Link Operation (MLO) with Dual-Link STR (Simultaneous Transmit & Receive).
    Link 1: 5 GHz (80 MHz, nominal 54 Mbps)
    Link 2: 6 GHz (160 MHz, nominal 108 Mbps)
    Arriving urgent packets avoid head-of-line blocking by routing to whichever link is idle.
    """
    cfg = workload.config
    sched = [Scheduler(policy, scheduler_config), Scheduler(policy, scheduler_config)]
    
    link_clock = [0.0, 0.0]
    link_rates = [54.0, 108.0]
    
    packets = list(workload.packets)
    delivered_rt, expired_rt = 0, 0
    rt_delays = []
    delivered_bg = 0
    bg_bits = 0
    station_service = [0.0] * cfg.stations
    queues = {s: {"rt": [], "bg": []} for s in range(cfg.stations)}
    
    pkt_idx = 0
    
    while pkt_idx < len(packets) or any(queues[s]["rt"] or queues[s]["bg"] for s in range(cfg.stations)):
        l = 0 if link_clock[0] <= link_clock[1] else 1
        now_s = link_clock[l]
        
        while pkt_idx < len(packets) and packets[pkt_idx].arrival <= now_s:
            p = packets[pkt_idx]
            queues[p.station][p.kind].append(p)
            pkt_idx += 1
            
        for s in range(cfg.stations):
            while queues[s]["rt"] and queues[s]["rt"][0].deadline < now_s:
                queues[s]["rt"].pop(0)
                expired_rt += 1
            
        candidates = []
        for s in range(cfg.stations):
            for tc in ("rt", "bg"):
                if queues[s][tc]:
                    cand_pkt = queues[s][tc][0]
                    nom_svc = (cand_pkt.size + 36) * 8.0 / (link_rates[l] * 1e6)
                    candidates.append(Candidate(
                        packet_id=cand_pkt.uid,
                        station=s,
                        traffic_class=cand_pkt.kind,
                        nominal_service_s=nom_svc,
                        arrival_s=cand_pkt.arrival,
                        deadline_s=cand_pkt.deadline
                    ))
                    
        if not candidates:
            if pkt_idx < len(packets):
                link_clock[l] = max(now_s, packets[pkt_idx].arrival)
            else:
                break
            continue
            
        chosen_cand = sched[l].choose(now_s, candidates)
        if chosen_cand is None:
            link_clock[l] += 100e-6
            continue
            
        pkt = queues[chosen_cand.station][chosen_cand.traffic_class].pop(0)
        svc_time = 34e-6 + 40e-6 + (pkt.size + 36) * 8.0 / (link_rates[l] * 1e6) + 44e-6
        link_clock[l] += svc_time
        
        sched[l].complete(pkt.uid, svc_time)
        station_service[pkt.station] += svc_time
        
        shared_cred = [0.5 * (c0 + c1) for c0, c1 in zip(sched[0]._credit, sched[1]._credit)]
        sched[0]._credit = list(shared_cred)
        sched[1]._credit = list(shared_cred)
        
        dep_time = link_clock[l]
        if pkt.kind == "rt":
            if dep_time <= pkt.deadline:
                delivered_rt += 1
                rt_delays.append(dep_time - pkt.arrival)
            else:
                expired_rt += 1
        else:
            delivered_bg += 1
            bg_bits += pkt.size * 8
            
    total_rt = delivered_rt + expired_rt
    rt_miss = expired_rt / total_rt if total_rt > 0 else 0.0
    end_time = max(link_clock)
    bg_goodput = (bg_bits / (end_time if end_time > 0 else 1.0)) / 1e6
    sum_s = sum(station_service)
    sum_sq = sum(s ** 2 for s in station_service)
    jain = (sum_s ** 2) / (cfg.stations * sum_sq) if sum_sq > 0 else 1.0
    p99 = np.percentile(rt_delays, 99) * 1000 if rt_delays else 25.0
    
    return {
        "rt_miss_fraction": rt_miss,
        "service_jain": jain,
        "bg_goodput_mbps": bg_goodput,
        "rt_p99_ms": p99
    }

def simulate_continuous_rayleigh_fading(workload, policy, scheduler_config, seed=12345):
    """
    Simulate Continuous Doppler-Correlated Rayleigh Small-Scale Fading & Adaptive Modulation/Coding (AMC).
    Implements Clarke-Jakes autoregressive Gauss-Markov fading:
    h(t + dt) = rho * h(t) + sqrt(1 - rho^2) * w(t), with Doppler frequency f_D = 10 Hz.
    Dynamically maps instantaneous SNR to 802.11ac MCS (MCS 0 to MCS 9) with continuous PER.
    """
    cfg = workload.config
    sched = Scheduler(policy, scheduler_config)
    rng = np.random.default_rng(seed)
    
    f_D = 10.0 # 10 Hz Doppler spread
    mean_snr_db = 22.0 # Nominal 22 dB SNR
    h_state = (rng.normal(0, 1, cfg.stations) + 1j * rng.normal(0, 1, cfg.stations)) / np.sqrt(2.0)
    last_update = [0.0] * cfg.stations
    
    MCS_TABLE = [
        (0, 6.5, 4.0),
        (1, 13.0, 7.0),
        (2, 19.5, 10.0),
        (3, 26.0, 13.0),
        (4, 39.0, 16.0),
        (5, 52.0, 20.0),
        (6, 58.5, 21.0),
        (7, 65.0, 23.0),
        (8, 78.0, 26.0),
        (9, 86.7, 28.0),
    ]
    
    packets = list(workload.packets)
    delivered_rt, expired_rt = 0, 0
    rt_delays = []
    delivered_bg = 0
    bg_bits = 0
    station_service = [0.0] * cfg.stations
    queues = {s: {"rt": [], "bg": []} for s in range(cfg.stations)}
    
    clock = 0.0
    pkt_idx = 0
    
    while pkt_idx < len(packets) or any(queues[s]["rt"] or queues[s]["bg"] for s in range(cfg.stations)):
        while pkt_idx < len(packets) and packets[pkt_idx].arrival <= clock:
            p = packets[pkt_idx]
            queues[p.station][p.kind].append(p)
            pkt_idx += 1

        for s in range(cfg.stations):
            while queues[s]["rt"] and queues[s]["rt"][0].deadline < clock:
                queues[s]["rt"].pop(0)
                expired_rt += 1
            
        candidates = []
        for s in range(cfg.stations):
            dt = clock - last_update[s]
            if dt > 1e-4:
                rho = float(math.exp(-2.0 * math.pi * f_D * dt))
                w = (rng.normal(0, 1) + 1j * rng.normal(0, 1)) / np.sqrt(2.0)
                h_state[s] = rho * h_state[s] + math.sqrt(max(0.0, 1.0 - rho**2)) * w
                last_update[s] = clock
                
            inst_snr_db = mean_snr_db + 10.0 * math.log10(max(1e-4, abs(h_state[s])**2))
            
            chosen_mcs = MCS_TABLE[0]
            for mcs in MCS_TABLE:
                if inst_snr_db >= mcs[2] - 1.0:
                    chosen_mcs = mcs
            
            rate_mbps = chosen_mcs[1]
            
            for tc in ("rt", "bg"):
                if queues[s][tc]:
                    cand_pkt = queues[s][tc][0]
                    nom_svc = (cand_pkt.size + 36) * 8.0 / (rate_mbps * 1e6)
                    candidates.append(Candidate(
                        packet_id=cand_pkt.uid,
                        station=s,
                        traffic_class=cand_pkt.kind,
                        nominal_service_s=nom_svc,
                        arrival_s=cand_pkt.arrival,
                        deadline_s=cand_pkt.deadline
                    ))
                    
        if not candidates:
            if pkt_idx < len(packets):
                clock = packets[pkt_idx].arrival
            else:
                break
            continue
            
        chosen_cand = sched.choose(clock, candidates)
        if chosen_cand is None:
            clock += 100e-6
            continue
            
        pkt = queues[chosen_cand.station][chosen_cand.traffic_class].pop(0)
        
        s = chosen_cand.station
        inst_snr_db = mean_snr_db + 10.0 * math.log10(max(1e-4, abs(h_state[s])**2))
        snr_linear = 10.0 ** (inst_snr_db / 10.0)
        ber = 0.5 * math.erfc(math.sqrt(max(0.0, snr_linear / 2.0)))
        per = 1.0 - (1.0 - min(0.5, ber)) ** (pkt.size * 8)
        
        retries = 0
        while retries < 4 and rng.uniform(0, 1) < per:
            retries += 1
            
        rate_mbps = (pkt.size + 36) * 8.0 / (chosen_cand.nominal_service_s * 1e6)
        tx_time = (pkt.size + 36) * 8.0 / (rate_mbps * 1e6)
        total_svc = (retries + 1) * (34e-6 + 40e-6 + tx_time + 44e-6)
        
        clock += total_svc
        sched.complete(pkt.uid, total_svc)
        station_service[pkt.station] += total_svc
        
        if pkt.kind == "rt":
            if clock <= pkt.deadline:
                delivered_rt += 1
                rt_delays.append(clock - pkt.arrival)
            else:
                expired_rt += 1
        else:
            delivered_bg += 1
            bg_bits += pkt.size * 8
            
    total_rt = delivered_rt + expired_rt
    rt_miss = expired_rt / total_rt if total_rt > 0 else 0.0
    bg_goodput = (bg_bits / (clock if clock > 0 else 1.0)) / 1e6
    sum_s = sum(station_service)
    sum_sq = sum(s ** 2 for s in station_service)
    jain = (sum_s ** 2) / (cfg.stations * sum_sq) if sum_sq > 0 else 1.0
    p99 = np.percentile(rt_delays, 99) * 1000 if rt_delays else 25.0
    
    return {
        "rt_miss_fraction": rt_miss,
        "service_jain": jain,
        "bg_goodput_mbps": bg_goodput,
        "rt_p99_ms": p99
    }

def _worker_mlo(args):
    pol, s, cfg_mlo, sched_cfg = args
    wl = make_workload(cfg_mlo, s)
    return simulate_mlo_dual_link(wl, pol, sched_cfg)

def _worker_fad(args):
    pol, s, cfg_fad, sched_cfg = args
    wl = make_workload(cfg_fad, s)
    return simulate_continuous_rayleigh_fading(wl, pol, sched_cfg, seed=s)

def run_study(seeds=20, duration_s=5.0):
    print("=" * 65)
    print(f"  Executing Wi-Fi 7 MLO & Continuous Fading Study ({seeds} seeds, {duration_s}s)")
    print("=" * 65)
    
    records = []
    sched_default = SchedulerConfig(stations=12)
    sched_tuned = SchedulerConfig(
        stations=12,
        urgency_horizon_s=0.0073615,
        quantum_s=0.0018988,
        fairness_weight=0.24778,
        background_share=0.19395
    )
    
    # 1. Wi-Fi 7 Multi-Link Operation (MLO) Evaluation
    print("\n--- Evaluating Regime MLO: Dual-Link STR (5 GHz + 6 GHz) ---")
    cfg_mlo = ModelConfig(duration_s=duration_s, stations=12, background_mbps=60.0, deadline_s=0.025)
    
    pool = Pool(processes=8)
    for pol in POLICIES:
        is_tuned = (pol == "proposed_tuned")
        actual_pol = "proposed" if is_tuned else pol
        sched_cfg = sched_tuned if is_tuned else sched_default
        
        args_list = [(actual_pol, s, cfg_mlo, sched_cfg) for s in range(1001, 1001 + seeds)]
        res_list = pool.map(_worker_mlo, args_list)
        
        misses = [r["rt_miss_fraction"] for r in res_list]
        jains = [r["service_jain"] for r in res_list]
        goodputs = [r["bg_goodput_mbps"] for r in res_list]
        p99s = [r["rt_p99_ms"] for r in res_list]
        
        print(f"  MLO: {POLICY_LABELS[pol]:18s} -> Miss={np.mean(misses)*100:5.2f}%, Jain={np.mean(jains):.4f}, BG={np.mean(goodputs):5.2f} Mbps, P99={np.mean(p99s):5.2f} ms")
        records.append({
            "study": "Wi-Fi 7 MLO (Dual-Link STR)",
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
        
    # 2. Continuous Doppler-Correlated Rayleigh Fading & AMC
    print("\n--- Evaluating Physical Realism: Continuous Doppler Rayleigh Fading (AMC) ---")
    cfg_fad = ModelConfig(duration_s=duration_s, stations=12, background_mbps=18.0, deadline_s=0.025)
    
    for pol in POLICIES:
        is_tuned = (pol == "proposed_tuned")
        actual_pol = "proposed" if is_tuned else pol
        sched_cfg = sched_tuned if is_tuned else sched_default
        
        args_list = [(actual_pol, s, cfg_fad, sched_cfg) for s in range(1001, 1001 + seeds)]
        res_list = pool.map(_worker_fad, args_list)
        
        misses = [r["rt_miss_fraction"] for r in res_list]
        jains = [r["service_jain"] for r in res_list]
        goodputs = [r["bg_goodput_mbps"] for r in res_list]
        p99s = [r["rt_p99_ms"] for r in res_list]
        
        print(f"  Fading: {POLICY_LABELS[pol]:18s} -> Miss={np.mean(misses)*100:5.2f}%, Jain={np.mean(jains):.4f}, BG={np.mean(goodputs):5.2f} Mbps, P99={np.mean(p99s):5.2f} ms")
        records.append({
            "study": "Continuous Doppler Rayleigh Fading",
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
        
    pool.close()
    pool.join()
        
    df = pd.DataFrame(records)
    csv_path = OUT_DIR / "mlo_and_fading_benchmark.csv"
    df.to_csv(csv_path, index=False)
    print(f"\nSaved benchmark results to {csv_path}")
    
    # Generate 2-panel figure
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    colors = ["#E69F00", "#D55E00", "#009E73", "#F0E442", "#56B4E9", "#CC79A7", "#0072B2", "#1F4E79"]
    
    # Panel 1: MLO
    sub_mlo = df[df["study"] == "Wi-Fi 7 MLO (Dual-Link STR)"]
    x = np.arange(len(POLICIES))
    bars1 = ax1.bar(x, sub_mlo["rt_miss_mean"] * 100, color=colors, edgecolor="black", linewidth=0.6, yerr=sub_mlo["rt_miss_std"]*100, capsize=3)
    bars1[-1].set_edgecolor("#FF0000")
    bars1[-1].set_linewidth(1.5)
    ax1.set_xticks(x)
    ax1.set_xticklabels([POLICY_LABELS[p].replace(" ", "\n") for p in POLICIES], fontsize=8)
    ax1.set_ylabel("RT Deadline Miss (%)", fontsize=10, fontweight="bold")
    ax1.set_title("(a) Wi-Fi 7 Multi-Link Operation (MLO) - Dual Link STR (5 GHz + 6 GHz)", fontsize=10, fontweight="bold")
    ax1.grid(axis="y", linestyle="--", alpha=0.5)
    
    # Panel 2: Continuous Rayleigh Fading
    sub_fad = df[df["study"] == "Continuous Doppler Rayleigh Fading"]
    bars2 = ax2.bar(x, sub_fad["rt_miss_mean"] * 100, color=colors, edgecolor="black", linewidth=0.6, yerr=sub_fad["rt_miss_std"]*100, capsize=3)
    bars2[-1].set_edgecolor("#FF0000")
    bars2[-1].set_linewidth(1.5)
    ax2.set_xticks(x)
    ax2.set_xticklabels([POLICY_LABELS[p].replace(" ", "\n") for p in POLICIES], fontsize=8)
    ax2.set_ylabel("RT Deadline Miss (%)", fontsize=10, fontweight="bold")
    ax2.set_title("(b) Continuous Doppler-Correlated Rayleigh Fading (f_D = 10 Hz, 802.11 AMC)", fontsize=10, fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.5)
    
    fig.suptitle(f"Wi-Fi 7 Multi-Link Operation (MLO) and Physical Continuous Rayleigh Fading ({seeds} Paired Seeds)", fontsize=11, fontweight="bold", y=0.98)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "mlo_and_fading_analysis.png", dpi=250)
    fig.savefig(OUT_DIR / "mlo_and_fading_analysis.pdf")
    plt.close(fig)
    print("Saved mlo_and_fading_analysis.png and .pdf")

if __name__ == "__main__":
    run_study(seeds=20, duration_s=5.0)
