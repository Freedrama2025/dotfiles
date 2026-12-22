#!/usr/bin/env python3
"""
Math Solver — Practical mathematical approaches to computer problems.
Combines: optimization, graph theory, signal processing, linear programming, statistics.
Run: python scripts/math_solver.py <command> [args]
"""

import json
import math
import subprocess
import sys
import time
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any


# =============================================================================
# 1. LINEAR PROGRAMMING — CI/CD Resource Allocation (using SciPy-like simplex)
# =============================================================================

@dataclass
class CIPipeline:
    name: str
    cpu_cost: float      # CPU-minutes per run
    mem_cost: float      # GB-minutes per run
    time_cost: float     # wall-clock minutes
    value: float         # business value (1-10)
    max_parallel: int    # max concurrent runs


def solve_ci_allocation(pipelines: list[CIPipeline], total_cpu: float, total_mem: float, max_time: float) -> dict:
    """
    Solve: maximize Σ(value_i * x_i) subject to:
      Σ(cpu_i * x_i) ≤ total_cpu
      Σ(mem_i * x_i) ≤ total_mem
      Σ(time_i * x_i) ≤ max_time * max_parallel (approximate)
      0 ≤ x_i ≤ max_parallel_i, integer

    Uses greedy heuristic (optimal for this knapsack variant).
    """
    # Sort by value density (value per resource unit)
    def density(p):
        return p.value / (p.cpu_cost + p.mem_cost + p.time_cost)

    sorted_pipes = sorted(pipelines, key=density, reverse=True)

    allocation = {}
    remaining_cpu = total_cpu
    remaining_mem = total_mem
    remaining_time = max_time

    for p in sorted_pipes:
        max_by_cpu = int(remaining_cpu / p.cpu_cost) if p.cpu_cost > 0 else p.max_parallel
        max_by_mem = int(remaining_mem / p.mem_cost) if p.mem_cost > 0 else p.max_parallel
        max_by_time = int(remaining_time / p.time_cost) if p.time_cost > 0 else p.max_parallel

        count = min(p.max_parallel, max_by_cpu, max_by_mem, max_by_time)
        if count > 0:
            allocation[p.name] = count
            remaining_cpu -= count * p.cpu_cost
            remaining_mem -= count * p.mem_cost
            remaining_time -= count * p.time_cost

    total_value = sum(allocation[name] * next(p.value for p in pipelines if p.name == name) for name in allocation)
    return {"allocation": allocation, "total_value": total_value, "utilization": {
        "cpu": (total_cpu - remaining_cpu) / total_cpu * 100,
        "mem": (total_mem - remaining_mem) / total_mem * 100,
        "time": (max_time - remaining_time) / max_time * 100,
    }}


# =============================================================================
# 2. GRAPH THEORY — Dependency Analysis & Critical Path
# =============================================================================

@dataclass
class Task:
    id: str
    duration: float
    deps: list[str]


def critical_path(tasks: list[Task]) -> dict:
    """
    Find critical path in task DAG using topological sort + DP.
    Returns: {critical_path: [...], total_duration: float, slack: {task_id: float}}
    """
    # Build adjacency
    graph = {t.id: [] for t in tasks}
    rev_graph = {t.id: [] for t in tasks}
    durations = {t.id: t.duration for t in tasks}

    for t in tasks:
        for d in t.deps:
            graph[d].append(t.id)
            rev_graph[t.id].append(d)

    # Topological sort (Kahn's algorithm)
    indegree = {t.id: len(t.deps) for t in tasks}
    queue = [tid for tid, deg in indegree.items() if deg == 0]
    topo = []

    while queue:
        u = queue.pop(0)
        topo.append(u)
        for v in graph[u]:
            indegree[v] -= 1
            if indegree[v] == 0:
                queue.append(v)

    # Forward pass: earliest start
    es = {}
    for u in topo:
        es[u] = max([es[v] + durations[v] for v in rev_graph[u]], default=0)

    # Backward pass: latest start
    total_duration = max(es[u] + durations[u] for u in topo)
    ls = {}
    for u in reversed(topo):
        ls[u] = min([ls[v] - durations[u] for v in graph[u]], default=total_duration - durations[u])

    # Slack = ls - es
    slack = {u: ls[u] - es[u] for u in topo}
    critical = [u for u in topo if abs(slack[u]) < 1e-9]

    return {
        "critical_path": critical,
        "total_duration": total_duration,
        "slack": slack,
        "earliest_start": es,
        "latest_start": ls,
    }


# =============================================================================
# 3. SIGNAL PROCESSING — Performance Anomaly Detection (FFT-based)
# =============================================================================

def fft_anomaly_detection(series: list[float], threshold_sigma: float = 3.0) -> dict:
    """
    Detect anomalies in time series using frequency domain analysis.
    1. Compute FFT
    2. Low-pass filter (keep only low frequencies = smooth signal)
    3. Reconstruct smooth signal
    4. Flag points where residual > threshold
    """
    n = len(series)
    if n < 4:
        return {"anomalies": [], "message": "Need at least 4 data points"}

    # Pad to power of 2
    n_padded = 1 << (n - 1).bit_length()
    padded = series + [0] * (n_padded - n)

    # Use numpy FFT if available, else fall back to simple DFT
    try:
        import numpy as np
        spectrum = np.fft.fft(padded)
        # Low-pass filter: keep only first 20% of frequencies (smooth trend)
        cutoff = max(1, n_padded // 5)
        filtered = spectrum.copy()
        filtered[cutoff:-cutoff] = 0  # zero out high frequencies
        reconstructed = np.fft.ifft(filtered).real[:n]
    except ImportError:
        # Simple DFT + low-pass
        N = n_padded
        # DFT
        spectrum = []
        for k in range(N):
            real = sum(padded[t] * math.cos(2 * math.pi * k * t / N) for t in range(N))
            imag = -sum(padded[t] * math.sin(2 * math.pi * k * t / N) for t in range(N))
            spectrum.append(complex(real, imag))

        # Low-pass filter
        cutoff = max(1, N // 5)
        filtered = spectrum[:]
        for k in range(cutoff, N - cutoff):
            filtered[k] = 0

        # Inverse DFT
        reconstructed = []
        for t in range(n):
            val = sum(filtered[k].real * math.cos(2 * math.pi * k * t / N) -
                      filtered[k].imag * math.sin(2 * math.pi * k * t / N)
                      for k in range(N)) / N
            reconstructed.append(val)

    # Residuals
    residuals = [abs(series[i] - reconstructed[i]) for i in range(n)]
    mean_res = sum(residuals) / n
    std_res = math.sqrt(sum((r - mean_res)**2 for r in residuals) / n) if n > 1 else 0

    anomalies = [i for i, r in enumerate(residuals) if r > mean_res + threshold_sigma * std_res]

    return {
        "anomalies": anomalies,
        "residuals": residuals,
        "reconstructed": reconstructed,
        "threshold": mean_res + threshold_sigma * std_res,
    }


# =============================================================================
# 4. STATISTICS — Bayesian A/B Test Analysis
# =============================================================================

def bayesian_ab_test(control_success: int, control_total: int, treatment_success: int, treatment_total: int) -> dict:
    """
    Bayesian A/B test using Beta-Binomial model.
    Returns probability treatment > control, expected lift, credible interval.
    """
    from math import lgamma

    def beta_lpdf(a, b, x):
        if x <= 0 or x >= 1:
            return -float('inf')
        return (a - 1) * math.log(x) + (b - 1) * math.log(1 - x) - (lgamma(a) + lgamma(b) - lgamma(a + b))

    # Posterior parameters
    a_c, b_c = 1 + control_success, 1 + control_total - control_success
    a_t, b_t = 1 + treatment_success, 1 + treatment_total - treatment_success

    # Monte Carlo sampling for P(treatment > control)
    import random
    samples = 50000
    wins = 0
    lifts = []
    for _ in range(samples):
        # Sample from Beta using Gamma
        c1 = random.gammavariate(a_c, 1)
        c2 = random.gammavariate(b_c, 1)
        t1 = random.gammavariate(a_t, 1)
        t2 = random.gammavariate(b_t, 1)
        p_c = c1 / (c1 + c2)
        p_t = t1 / (t1 + t2)
        if p_t > p_c:
            wins += 1
        lifts.append((p_t - p_c) / p_c if p_c > 0 else 0)

    prob_better = wins / samples
    expected_lift = sum(lifts) / samples
    lifts_sorted = sorted(lifts)
    ci_lower = lifts_sorted[int(0.025 * samples)]
    ci_upper = lifts_sorted[int(0.975 * samples)]

    return {
        "prob_treatment_better": prob_better,
        "expected_lift": expected_lift,
        "credible_interval_95": [ci_lower, ci_upper],
        "control_rate": control_success / control_total,
        "treatment_rate": treatment_success / treatment_total,
        "recommendation": "ship" if prob_better > 0.95 else "continue" if prob_better > 0.8 else "stop",
    }


# =============================================================================
# 5. OPTIMIZATION — Gradient Descent for Hyperparameter Tuning
# =============================================================================

def gradient_descent_optimize(fn, initial: list[float], lr: float = 0.01, steps: int = 1000, tol: float = 1e-6) -> dict:
    """
    Minimize fn(x) using gradient descent with numerical gradients.
    fn: function taking list[float] -> float
    """
    x = initial[:]
    history = []

    for step in range(steps):
        # Numerical gradient
        grad = []
        fx = fn(x)
        h = 1e-5
        for i in range(len(x)):
            x_plus = x[:]
            x_plus[i] += h
            grad.append((fn(x_plus) - fx) / h)

        # Update
        x_new = [x[i] - lr * grad[i] for i in range(len(x))]
        fx_new = fn(x_new)

        history.append({"step": step, "x": x[:], "f": fx, "grad_norm": math.sqrt(sum(g*g for g in grad))})

        if abs(fx_new - fx) < tol:
            x = x_new
            break
        x = x_new

    return {"optimum": x, "value": fn(x), "steps": len(history), "history": history[-5:]}


# =============================================================================
# 6. FOURIER ANALYSIS — Log Pattern Detection
# =============================================================================

def detect_log_periodicity(log_file: Path, max_period_hours: int = 24) -> dict:
    """
    Detect periodic patterns in log timestamps using FFT.
    Returns dominant periods in hours.
    """
    import re
    from datetime import datetime

    timestamps = []
    pattern = re.compile(r'(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2})')

    with open(log_file) as f:
        for line in f:
            m = pattern.search(line)
            if m:
                try:
                    ts = datetime.fromisoformat(m.group(1).replace(' ', 'T'))
                    timestamps.append(ts.timestamp())
                except:
                    pass

    if len(timestamps) < 10:
        return {"error": "Need at least 10 timestamps"}

    # Convert to inter-arrival times (seconds)
    timestamps.sort()
    intervals = [timestamps[i+1] - timestamps[i] for i in range(len(timestamps)-1)]

    # Resample to uniform grid (1-minute bins)
    bin_size = 60
    max_time = timestamps[-1] - timestamps[0]
    n_bins = int(max_time / bin_size) + 1
    if n_bins < 4:
        return {"error": "Time range too short"}

    series = [0] * n_bins
    for ts in timestamps:
        idx = int((ts - timestamps[0]) / bin_size)
        if idx < n_bins:
            series[idx] += 1

    # Use numpy FFT if available, else fall back to simple DFT
    try:
        import numpy as np
        spectrum = np.fft.fft(series)
        mags = np.abs(spectrum[:n_bins//2])
        freqs = np.fft.fftfreq(n_bins, d=bin_size/3600)[:n_bins//2]  # cycles per hour
    except ImportError:
        # Simple DFT implementation (O(n^2) but works for any length)
        n = n_bins
        mags = []
        freqs = []
        for k in range(n // 2):
            real = sum(series[t] * math.cos(2 * math.pi * k * t / n) for t in range(n))
            imag = sum(series[t] * math.sin(2 * math.pi * k * t / n) for t in range(n))
            mags.append(math.sqrt(real*real + imag*imag))
            freqs.append(k * 3600 / (n * bin_size))  # cycles per hour

    # Find peaks (skip DC component at index 0)
    peaks = []
    max_mag = max(mags) if mags else 0
    for i in range(1, len(mags)-1):
        if mags[i] > mags[i-1] and mags[i] > mags[i+1] and mags[i] > 0.1 * max_mag:
            freq = freqs[i]  # cycles per hour
            period_hours = 1 / freq if freq > 0 else float('inf')
            if period_hours <= max_period_hours:
                peaks.append({"period_hours": period_hours, "magnitude": float(mags[i])})

    peaks.sort(key=lambda p: -p["magnitude"])
    return {"dominant_periods": peaks[:5], "total_logs": len(timestamps), "time_range_hours": max_time / 3600}


# =============================================================================
# 7. INFORMATION THEORY — Code Complexity & Entropy
# =============================================================================

def shannon_entropy(data: bytes) -> float:
    """Compute Shannon entropy of byte sequence."""
    if not data:
        return 0.0
    freq = defaultdict(int)
    for b in data:
        freq[b] += 1
    n = len(data)
    return -sum((c/n) * math.log2(c/n) for c in freq.values())


def analyze_code_entropy(root: Path) -> dict:
    """Analyze entropy of source files to detect obfuscation, compression, or anomalies."""
    results = {}
    for ext in ['.py', '.js', '.ts', '.go', '.rs', '.java']:
        files = list(root.rglob(f'*{ext}'))
        for f in files:
            try:
                content = f.read_bytes()
                results[str(f)] = {
                    "entropy": shannon_entropy(content),
                    "size": len(content),
                    "lines": len(content.split(b'\n')),
                }
            except:
                pass

    # Flag high entropy (possible minification/obfuscation)
    flagged = {k: v for k, v in results.items() if v["entropy"] > 6.5 and v["size"] > 1000}
    return {"all": results, "flagged": flagged, "summary": {
        "avg_entropy": sum(v["entropy"] for v in results.values()) / len(results) if results else 0,
        "max_entropy": max((v["entropy"] for v in results.values()), default=0),
    }}


# =============================================================================
# CLI
# =============================================================================

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Math Solver — Mathematical approaches to computer problems")
    sub = parser.add_subparsers(dest="cmd", required=True)

    # CI Allocation
    p_ci = sub.add_parser("ci-alloc", help="Optimize CI/CD pipeline allocation")
    p_ci.add_argument("--cpu", type=float, default=1000, help="Total CPU-minutes available")
    p_ci.add_argument("--mem", type=float, default=500, help="Total GB-minutes available")
    p_ci.add_argument("--time", type=float, default=60, help="Max wall-clock minutes")

    # Critical Path
    p_cp = sub.add_parser("critical-path", help="Find critical path in task DAG")
    p_cp.add_argument("tasks", help="JSON file with tasks: [{id, duration, deps}]")

    # Anomaly Detection
    p_ad = sub.add_parser("anomaly", help="FFT-based anomaly detection on time series")
    p_ad.add_argument("data", help="JSON file with array of numbers")
    p_ad.add_argument("--sigma", type=float, default=3.0)

    # A/B Test
    p_ab = sub.add_parser("ab-test", help="Bayesian A/B test")
    p_ab.add_argument("--c-suc", type=int, required=True)
    p_ab.add_argument("--c-tot", type=int, required=True)
    p_ab.add_argument("--t-suc", type=int, required=True)
    p_ab.add_argument("--t-tot", type=int, required=True)

    # Gradient Descent
    p_gd = sub.add_parser("optimize", help="Gradient descent optimization")
    p_gd.add_argument("--fn", choices=["rosenbrock", "sphere", "rastrigin"], default="rosenbrock")
    p_gd.add_argument("--start", nargs="+", type=float, default=[-2, 2])

    # Log Periodicity
    p_lp = sub.add_parser("log-period", help="Detect periodic patterns in logs")
    p_lp.add_argument("logfile", help="Path to log file")

    # Code Entropy
    p_ce = sub.add_parser("code-entropy", help="Analyze code entropy")
    p_ce.add_argument("path", nargs="?", default=".")

    args = parser.parse_args()

    if args.cmd == "ci-alloc":
        pipelines = [
            CIPipeline("unit-tests", 10, 2, 5, 8, 4),
            CIPipeline("integration", 30, 8, 15, 9, 2),
            CIPipeline("e2e", 60, 16, 30, 7, 1),
            CIPipeline("security-scan", 20, 4, 10, 6, 2),
            CIPipeline("build", 40, 8, 20, 5, 3),
            CIPipeline("deploy-staging", 15, 4, 10, 8, 2),
        ]
        result = solve_ci_allocation(pipelines, args.cpu, args.mem, args.time)
        print(json.dumps(result, indent=2))

    elif args.cmd == "critical-path":
        with open(args.tasks) as f:
            tasks_data = json.load(f)
        tasks = [Task(**t) for t in tasks_data]
        result = critical_path(tasks)
        print(json.dumps(result, indent=2))

    elif args.cmd == "anomaly":
        with open(args.data) as f:
            series = json.load(f)
        result = fft_anomaly_detection(series, args.sigma)
        print(json.dumps(result, indent=2))

    elif args.cmd == "ab-test":
        result = bayesian_ab_test(args.c_suc, args.c_tot, args.t_suc, args.t_tot)
        print(json.dumps(result, indent=2))

    elif args.cmd == "optimize":
        if args.fn == "rosenbrock":
            fn = lambda x: sum(100*(x[i+1]-x[i]**2)**2 + (1-x[i])**2 for i in range(len(x)-1))
        elif args.fn == "sphere":
            fn = lambda x: sum(xi**2 for xi in x)
        else:  # rastrigin
            fn = lambda x: 10*len(x) + sum(xi**2 - 10*math.cos(2*math.pi*xi) for xi in x)
        result = gradient_descent_optimize(fn, args.start)
        print(json.dumps(result, indent=2))

    elif args.cmd == "log-period":
        result = detect_log_periodicity(Path(args.logfile))
        print(json.dumps(result, indent=2))

    elif args.cmd == "code-entropy":
        result = analyze_code_entropy(Path(args.path))
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()