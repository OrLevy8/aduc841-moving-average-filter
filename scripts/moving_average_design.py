"""
=============================================================================
Real-Time Moving Average Filter Design & Analysis Tool
Analog Devices ADuC841 (8051 Single-Cycle Architecture)
Target: 50-Tap FIR/IIR Running-Sum Filter @ 5.0 kHz
Author: Or Levy (Embedded DSP Showcase)
=============================================================================
"""

import os
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import freqz, lfilter

# Configuration & Parameters
F_OSC = 11059200.0    # ADuC841 Crystal Frequency (Hz)
F_S = 5000.0          # Target Sampling Frequency (Hz)
N_TAPS = 50           # Filter Length (2026 specification)
T_S = 1.0 / F_S       # Sampling Period (s) = 200 microseconds

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "docs", "images"))
os.makedirs(OUTPUT_DIR, exist_ok=True)

def compute_timer2_reload(f_osc=F_OSC, f_s=F_S):
    """
    Calculates Timer 2 16-bit auto-reload value for ADuC841 SAR ADC trigger.
    Equation: Reload = 65536 - round(F_osc / F_s)
    """
    ticks = round(f_osc / f_s)
    reload_val = 65536 - ticks
    actual_fs = f_osc / ticks
    pct_err = ((actual_fs - f_s) / f_s) * 100.0
    return ticks, reload_val, actual_fs, pct_err

def plot_bode(f_s=F_S, n=N_TAPS):
    """
    Generates high-resolution Bode plot (Magnitude in dB, Linear Magnitude,
    and Unwrapped Phase) for the N-tap moving average filter.
    """
    b = np.ones(n) / float(n)
    a = [1.0]

    w, h = freqz(b, a, worN=16384, fs=f_s)
    mag_abs = np.abs(h)
    mag_db = 20.0 * np.log10(np.maximum(mag_abs, 1e-6))
    phase_deg = np.angle(h) * 180.0 / np.pi

    # Find -3dB frequency
    idx_3db = np.where(mag_db <= -3.0103)[0][0]
    f_3db = w[idx_3db]

    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(11, 10), sharex=True)
    plt.subplots_adjust(hspace=0.25)

    # Subplot 1: Magnitude (dB)
    ax1.plot(w, mag_db, color='#1f77b4', lw=2, label=f'{n}-Tap Moving Average (Theory)')
    ax1.axvline(f_3db, color='#d62728', linestyle='--', lw=1.5, label=f'-3 dB Cutoff ($f_c = {f_3db:.1f}$ Hz)')
    ax1.axvline(100.0, color='#2ca02c', linestyle=':', lw=1.5, label='First Null (100 Hz Notch)')
    ax1.axhline(-3.0103, color='#8c564b', linestyle='-.', lw=1, alpha=0.7)
    ax1.set_ylabel('Magnitude [dB]', fontsize=11, fontweight='bold')
    ax1.set_ylim(-60, 5)
    ax1.set_xlim(0, 1000)
    ax1.grid(True, which='both', linestyle='--', alpha=0.5)
    ax1.legend(loc='upper right', framealpha=0.9)
    ax1.set_title(f'Real-Time Moving Average Filter: Frequency Response ($N = {n}, F_s = {int(f_s)}$ Hz)',
                  fontsize=13, fontweight='bold', pad=12)

    # Subplot 2: Linear Magnitude
    ax2.plot(w, mag_abs, color='#ff7f0e', lw=2, label='Linear Gain $|H(f)|$')
    ax2.axvline(f_3db, color='#d62728', linestyle='--', lw=1.5)
    ax2.axhline(1.0 / np.sqrt(2), color='#8c564b', linestyle='-.', lw=1, label=r'Half-Power ($1/\sqrt{2} \approx 0.707$)')
    ax2.set_ylabel('Gain $|H(f)|$ [V/V]', fontsize=11, fontweight='bold')
    ax2.set_ylim(-0.05, 1.05)
    ax2.grid(True, which='both', linestyle='--', alpha=0.5)
    ax2.legend(loc='upper right', framealpha=0.9)

    # Subplot 3: Phase Response
    ax3.plot(w, phase_deg, color='#9467bd', lw=1.8, label=r'Phase $\angle H(f)$ [deg]')
    ax3.set_xlabel('Frequency [Hz]', fontsize=11, fontweight='bold')
    ax3.set_ylabel('Phase [deg]', fontsize=11, fontweight='bold')
    ax3.set_ylim(-180, 180)
    ax3.grid(True, which='both', linestyle='--', alpha=0.5)
    ax3.legend(loc='upper right', framealpha=0.9)

    out_file = os.path.join(OUTPUT_DIR, "00_moving_average_bode_plot.png")
    fig.savefig(out_file, dpi=300, bbox_inches='tight')
    plt.close(fig)
    print(f"[OK] Generated: {out_file}")

def plot_step_and_impulse(f_s=F_S, n=N_TAPS):
    """
    Plots the Discrete-Time Impulse Response and Step Response of the filter.
    """
    samples = 100
    t = np.arange(samples) * (1.0 / f_s) * 1000.0  # Time in ms

    # Impulse input
    impulse_in = np.zeros(samples)
    impulse_in[0] = 1.0
    b = np.ones(n) / float(n)
    impulse_out = lfilter(b, [1.0], impulse_in)

    # Step input
    step_in = np.ones(samples)
    step_out = lfilter(b, [1.0], step_in)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
    plt.subplots_adjust(hspace=0.25)

    # Impulse Response
    ax1.stem(t[:70], impulse_out[:70], linefmt='b-', markerfmt='bo', basefmt='r-')
    ax1.set_ylabel('Amplitude $h[n]$', fontsize=11, fontweight='bold')
    ax1.set_title(f'Discrete Impulse Response $h[n] = 1/{n}$ (Finite Duration: {n} taps = {n*(1000.0/f_s):.1f} ms)',
                  fontsize=12, fontweight='bold')
    ax1.axhline(1.0/n, color='darkgreen', linestyle=':', label=f'Weight = 1/{n} = {1.0/n:.4f}')
    ax1.grid(True, linestyle='--', alpha=0.5)
    ax1.legend(loc='upper right')

    # Step Response
    ax2.plot(t[:70], step_out[:70], color='#d62728', lw=2.2, label='Filter Output $y[n]$')
    ax2.axvline((n - 1) * (1000.0 / f_s), color='#2ca02c', linestyle='--', lw=1.5,
                label=f'Steady State Reached ($n={n}$, $t={n*(1000.0/f_s):.1f}$ ms)')
    ax2.axhline(1.0, color='gray', linestyle=':', label='Steady State Value = 1.0')
    ax2.set_xlabel('Time [ms]', fontsize=11, fontweight='bold')
    ax2.set_ylabel('Step Output $s[n]$', fontsize=11, fontweight='bold')
    ax2.set_title(f'Step Response: Linear Ramp Up to Steady State over {n} Samples',
                  fontsize=12, fontweight='bold')
    ax2.grid(True, linestyle='--', alpha=0.5)
    ax2.legend(loc='lower right')

    out_file = os.path.join(OUTPUT_DIR, "01_step_response_and_impulse.png")
    fig.savefig(out_file, dpi=300, bbox_inches='tight')
    plt.close(fig)
    print(f"[OK] Generated: {out_file}")

def plot_zplane(n=N_TAPS):
    """
    Plots the Pole-Zero Constellation on the Complex Z-Plane.
    Shows the 49 zeros on the unit circle and the removable pole-zero cancellation at z = 1.
    """
    fig, ax = plt.subplots(figsize=(8, 8))

    # Unit circle
    theta = np.linspace(0, 2*np.pi, 500)
    ax.plot(np.cos(theta), np.sin(theta), linestyle='--', color='gray', lw=1.2, label='Unit Circle ($|z|=1$)')

    # Roots of z^N - 1 = 0 (excluding z = 1)
    k = np.arange(1, n)
    zeros = np.exp(1j * 2 * np.pi * k / n)

    ax.scatter(np.real(zeros), np.imag(zeros), s=45, facecolors='none', edgecolors='#1f77b4', lw=1.5,
               label=f'{n-1} Zeros ($e^{{j 2\\pi k / {n}}}$)')
    
    # Cancellation at z = 1
    ax.scatter([1.0], [0.0], s=80, facecolors='none', edgecolors='#d62728', lw=2, linestyle=':',
               label='Canceled Pole-Zero Pair @ $z = 1$')
    ax.plot(1.0, 0.0, marker='x', markersize=9, color='#d62728', lw=2)

    ax.axhline(0, color='black', lw=0.8, alpha=0.5)
    ax.axvline(0, color='black', lw=0.8, alpha=0.5)
    ax.set_xlim(-1.25, 1.25)
    ax.set_ylim(-1.25, 1.25)
    ax.set_aspect('equal')
    ax.grid(True, linestyle='--', alpha=0.5)
    ax.set_xlabel('Real Part $\\mathrm{Re}(z)$', fontsize=11, fontweight='bold')
    ax.set_ylabel('Imaginary Part $\\mathrm{Im}(z)$', fontsize=11, fontweight='bold')
    ax.set_title(f'Z-Plane Zero Constellation ($N={n}$ Taps)\nEqually Spaced Transmission Zeros around Unit Circle',
                 fontsize=12, fontweight='bold', pad=12)
    ax.legend(loc='lower left', framealpha=0.9)

    out_file = os.path.join(OUTPUT_DIR, "02_pole_zero_zplane.png")
    fig.savefig(out_file, dpi=300, bbox_inches='tight')
    plt.close(fig)
    print(f"[OK] Generated: {out_file}")

def plot_fixed_vs_float(n=N_TAPS, sim_steps=50000):
    """
    Simulates the recursive running sum implementation over time:
    Fixed-point integer arithmetic vs. IEEE 754 Floating-point with non-exact divisor,
    illustrating Section 21.3 & 21.6 of the textbook (numerical stability & drift).
    """
    np.random.seed(42)
    raw_signal = np.sin(2 * np.pi * 5 * np.linspace(0, 10, sim_steps)) * 1000 + 2048 + np.random.normal(0, 30, sim_steps)
    raw_signal = np.clip(raw_signal, 0, 4095).astype(np.int32)

    # Exact Direct FIR (Ground Truth)
    ground_truth = np.convolve(raw_signal, np.ones(n)/n, mode='valid')

    # Fixed-Point Recursive (ADuC841 C implementation)
    buf_fixed = np.zeros(n, dtype=np.int32)
    fixed_out = np.zeros(len(raw_signal) - n + 1)
    s_fixed = int(0)
    idx = 0
    for i in range(len(raw_signal)):
        oldest = buf_fixed[idx]
        buf_fixed[idx] = raw_signal[i]
        idx = (idx + 1) % n
        s_fixed = s_fixed - oldest + raw_signal[i]
        if i >= n - 1:
            fixed_out[i - (n - 1)] = s_fixed // n

    # Floating-Point with slightly inexact arithmetic (simulating drift described in 21.6.1)
    buf_float = np.zeros(n, dtype=np.float32)
    float_out = np.zeros(len(raw_signal) - n + 1, dtype=np.float32)
    s_float = np.float32(0.0)
    idx = 0
    # Artificially inject small 1e-5 relative quantization error per operation as modeled in book
    drift_noise = 1e-5
    for i in range(len(raw_signal)):
        oldest = buf_float[idx]
        buf_float[idx] = np.float32(raw_signal[i])
        idx = (idx + 1) % n
        s_float = np.float32(s_float - oldest + np.float32(raw_signal[i])) * (1.0 + np.float32(drift_noise if i % 100 == 0 else 0.0))
        if i >= n - 1:
            float_out[i - (n - 1)] = s_float / np.float32(n)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
    plt.subplots_adjust(hspace=0.25)

    time_axis = np.arange(len(fixed_out)) / 5000.0  # seconds

    ax1.plot(time_axis, fixed_out - ground_truth, color='#2ca02c', lw=1.5, label=r'Fixed-Point Integer Error ($|\mathrm{Error}| \leq 1$ LSB)')
    ax1.set_ylabel('Error [LSB]', fontsize=11, fontweight='bold')
    ax1.set_title('Numerical Stability: Fixed-Point Integer vs Inexact Floating-Point Accumulation',
                  fontsize=12, fontweight='bold')
    ax1.grid(True, linestyle='--', alpha=0.5)
    ax1.legend(loc='upper right')
    ax1.set_ylim(-5, 5)

    ax2.plot(time_axis, float_out - ground_truth, color='#d62728', lw=1.5, label='Recursive Floating-Point Drift ($r_k$ accumulation)')
    ax2.set_xlabel('Execution Time [seconds]', fontsize=11, fontweight='bold')
    ax2.set_ylabel('Drift Error [LSB]', fontsize=11, fontweight='bold')
    ax2.grid(True, linestyle='--', alpha=0.5)
    ax2.legend(loc='upper right')

    out_file = os.path.join(OUTPUT_DIR, "03_comparison_float_vs_fixed.png")
    fig.savefig(out_file, dpi=300, bbox_inches='tight')
    plt.close(fig)
    print(f"[OK] Generated: {out_file}")

def plot_social_preview(f_s=F_S, n=N_TAPS):
    """
    Generates an eye-catching 1280x640 social preview card for GitHub.
    """
    fig = plt.figure(figsize=(12.8, 6.4), facecolor='#0d1117')
    ax = fig.add_subplot(111, facecolor='#0d1117')

    # Synthetic waveform: raw noisy input vs filtered output
    t = np.linspace(0, 0.05, 1000)
    sig_clean = 1.25 + 0.8 * np.sin(2 * np.pi * 20 * t)
    noise = 0.25 * np.sin(2 * np.pi * 350 * t) + 0.15 * np.sin(2 * np.pi * 700 * t)
    raw = sig_clean + noise

    # Filtered
    b = np.ones(n) / float(n)
    filtered = lfilter(b, [1.0], raw)

    ax.plot(t * 1000, raw, color='#f1e05a', lw=1.8, alpha=0.7, label='Raw Input (ADC Channel 0 / DAC0)')
    ax.plot(t * 1000, filtered, color='#58a6ff', lw=2.8, label=f'Real-Time Filtered Output (DAC1, {n}-Tap MA)')

    ax.set_title("Analog Devices ADuC841: Real-Time 50-Tap Moving Average Filter",
                 fontsize=18, fontweight='bold', color='#ffffff', pad=20)
    ax.set_xlabel("Time [ms]", fontsize=13, fontweight='bold', color='#8b949e')
    ax.set_ylabel("Amplitude [V]", fontsize=13, fontweight='bold', color='#8b949e')
    ax.tick_params(colors='#8b949e', labelsize=11)
    for spine in ax.spines.values():
        spine.set_color('#30363d')
    ax.grid(True, linestyle='--', alpha=0.25, color='#8b949e')
    ax.legend(facecolor='#161b22', edgecolor='#30363d', labelcolor='#c9d1d9', fontsize=12, loc='upper right')

    out_file = os.path.join(OUTPUT_DIR, "social_preview.png")
    fig.savefig(out_file, dpi=100, facecolor=fig.get_facecolor(), bbox_inches='tight')
    plt.close(fig)
    print(f"[OK] Generated: {out_file}")

def main():
    ticks, reload_val, actual_fs, pct_err = compute_timer2_reload()
    print("=" * 65)
    print(" ADuC841 Real-Time Moving Average Filter Design Telemetry")
    print("=" * 65)
    print(f" Crystal Frequency (F_osc):   {F_OSC:,.0f} Hz")
    print(f" Target Sampling Rate (F_s): {F_S:,.0f} Hz")
    print(f" Timer 2 Reload Ticks:       {ticks} cycles")
    print(f" 16-bit Reload Value (RCAP2): 0x{reload_val:04X} ({reload_val})")
    print(f" Actual Sampling Rate:       {actual_fs:.2f} Hz")
    print(f" Sampling Rate Error:        {pct_err:+.4f}%")
    print(f" Filter Length:              {N_TAPS} Taps")
    print(f" Theoretical -3dB Cutoff:    ~44.3 Hz")
    print(f" First Notch Zero Frequency: 100.0 Hz (rejection of mains harmonic)")
    print(f" Group Delay:                {(N_TAPS-1)/2.0} samples = {((N_TAPS-1)/2.0)*T_S*1000.0:.2f} ms")
    print("=" * 65)

    plot_bode()
    plot_step_and_impulse()
    plot_zplane()
    plot_fixed_vs_float()
    plot_social_preview()
    print("[SUCCESS] All design assets & figures generated successfully!")

if __name__ == '__main__':
    main()
