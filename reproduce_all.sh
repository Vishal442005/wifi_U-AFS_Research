#!/usr/bin/env bash
# ==============================================================================
# Master Reproducibility Script for U-AFS Wi-Fi Scheduling Research
# ==============================================================================
set -e

echo "======================================================================"
echo "  U-AFS: Urgency-Aware Fair Scheduler — Full Reproduction Pipeline"
echo "======================================================================"

# Step 1: Run Unit Tests
echo -e "\n[1/5] Executing Complete Unit Test Suite..."
python3 -m unittest -v test_schedulers.py
python3 -m unittest -v test_simulator.py

# Step 2: SPSA Autotuning Verification
echo -e "\n[2/5] Verifying SPSA Parameter Autotuner..."
python3 autotuner.py --n-iter 20 --train-seeds 5 --held-seeds 5 --out tuning_results

# Step 3: Definitive 5-Regime Multi-Seed Benchmark
echo -e "\n[3/5] Running Definitive Cross-Regime Benchmark (800 Monte Carlo runs)..."
python3 run_definitive_research_study.py

# Step 4: Wi-Fi 7 MLO & Continuous Doppler Rayleigh Fading Study
echo -e "\n[4/5] Running Wi-Fi 7 MLO and Continuous Fading Study (20 Paired Seeds)..."
python3 run_mlo_and_fading_study.py

# Step 5: ns-3 MAC/PHY CSMA/CA Contention Cross-Validation
echo -e "\n[5/5] Running ns-3 MAC/PHY Contention Cross-Validation..."
python3 ns3_bridge.py --mode compare

echo -e "\n======================================================================"
echo "  Reproduction Completed Successfully!"
echo "  All figures and tables have been generated in:"
echo "    - advanced_results/ (Fig. 7.4, 7.5, 7.6, benchmark CSVs)"
echo "    - ns3_results/      (Fig. 7.7, ns3_vs_python.json)"
echo "    - tuning_results/   (convergence.png, held_out.json)"
echo "======================================================================"
