"""
daq_sweep_simulator.py

A small, self-contained simulator that mimics a PXI/SMU-style automated test
sweep: it sweeps a bias voltage, "measures" a current at each step (with
realistic instrument noise), logs every reading to a timestamped CSV file,
and flags any out-of-spec readings -- the same basic pattern used in real
automated device-characterization test benches (instrument control loop ->
data logging -> pass/fail flagging).

All data here is synthetically generated. No proprietary or lab-specific
data, equipment, or methodology is used.

Author: Roktim Moran
"""

import csv
import time
import numpy as np
import matplotlib.pyplot as plt


class SimulatedSMU:
    """
    Stand-in for a real Source-Measure Unit (SMU). In a real PXI/LabVIEW
    setup, this class would be replaced by actual VISA/instrument-driver
    calls (e.g. via NI-DAQmx or a SCPI command layer). Keeping the same
    interface (set_voltage / measure_current) means the rest of the sweep
    logic below would not need to change when swapped onto real hardware.
    """

    def __init__(self, vt=0.7, kn_wl=2e-3, noise_std=5e-6, seed=42):
        self.vt = vt
        self.kn_wl = kn_wl
        self.noise_std = noise_std
        self.rng = np.random.default_rng(seed)

    def set_voltage(self, vgs):
        self._vgs = vgs

    def measure_current(self, vds=3.0):
        vov = max(self._vgs - self.vt, 0)
        ideal_current = 0.5 * self.kn_wl * vov ** 2
        noise = self.rng.normal(0, self.noise_std)
        return max(ideal_current + noise, 0.0)


def run_sweep(v_start=0.0, v_stop=3.5, v_step=0.05, spec_max_ma=6.0,
              log_path="sweep_log.csv"):
    """
    Runs a voltage sweep, logs every measurement, and flags readings that
    exceed a pass/fail spec limit -- the same shape as a real automated
    characterization test.
    """
    smu = SimulatedSMU()
    voltages = np.arange(v_start, v_stop + v_step, v_step)

    results = []
    with open(log_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "V_GS (V)", "I_D (mA)", "status"])

        for vgs in voltages:
            smu.set_voltage(vgs)
            i_d_ma = smu.measure_current() * 1e3
            status = "FAIL" if i_d_ma > spec_max_ma else "PASS"
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

            writer.writerow([timestamp, f"{vgs:.3f}", f"{i_d_ma:.5f}", status])
            results.append((vgs, i_d_ma, status))

    return results, log_path


def plot_sweep(results):
    voltages = [r[0] for r in results]
    currents = [r[1] for r in results]
    fails = [(v, i) for v, i, s in results if s == "FAIL"]

    plt.figure(figsize=(7, 5))
    plt.plot(voltages, currents, color="teal", label="Measured I_D")
    if fails:
        fv, fi = zip(*fails)
        plt.scatter(fv, fi, color="crimson", zorder=5, label="FAIL (out of spec)")

    plt.title("Simulated Automated Sweep: I_D vs V_GS")
    plt.xlabel("V_GS (V)")
    plt.ylabel("I_D (mA)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("sweep_result.png", dpi=150)
    plt.show()


if __name__ == "__main__":
    results, log_path = run_sweep()
    n_fail = sum(1 for r in results if r[2] == "FAIL")
    print(f"Sweep complete: {len(results)} points logged to {log_path}")
    print(f"{n_fail} point(s) flagged FAIL against spec.")
    plot_sweep(results)
