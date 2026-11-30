# Real-Time 50-Tap Moving Average Filter on ADuC841 (8051 Architecture)

[![Platform: ADuC841 / 8051](https://img.shields.io/badge/Platform-ADuC841%20(8051)-orange.svg)](https://www.analog.com/en/products/aduc841.html)
[![Architecture: Bare-Metal](https://img.shields.io/badge/Architecture-Bare--Metal%20C-brightgreen.svg)](#-system-architecture)
[![DSP: Fixed-Point 50-Tap MA](https://img.shields.io/badge/DSP-Fixed--Point%2050--Tap%20MA-blue.svg)](#-mathematical-model--fixed-point-dsp)
[![Timing: 5.0 kHz / 200 µs](https://img.shields.io/badge/Timing-5.0%20kHz%20%2F%20200%20%C2%B5s-purple.svg)](#-hardware--toolchain-specifications)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**[English](README.md) • [עברית (Hebrew)](README.he.md)**

**[Highlights](#-key-engineering-highlights) • [Architecture](#-system-architecture) • [DSP Model](#-mathematical-model--fixed-point-dsp) • [Verification](#-verification--bode-analysis) • [Repository Structure](#-repository-structure) • [Build & Flash](#-building--flashing)**

A bare-metal embedded C implementation of a **Real-Time 50-Tap Recursive Moving Average Low-Pass Filter** running on an **Analog Devices ADuC841** microcontroller (pipelined single-cycle 8051 core).

The system samples analog input data via a deterministic hardware timer trigger ($F_s = 5000\text{ Hz}$, $T_s = 200\text{ }\mu\text{s}$), executes fixed-point recursive accumulation using an $O(1)$ circular buffer residing in fast internal RAM (`idata`), and drives dual on-chip 12-bit DACs to benchmark the raw input against the filtered output in real time on an oscilloscope.

<div align="center">
  <a href="docs/images/hardware_setup.jpg">
    <img src="docs/images/hardware_setup.jpg" alt="ADuC841 MicroConverter SAR Evaluation Board" width="620" />
  </a>
  <p><em>Hardware Setup: Analog Devices ADuC841 MicroConverter SAR Evaluation Board running real-time DSP firmware</em></p>
</div>

---

## 🚀 Key Engineering Highlights

- **Deterministic Hard Real-Time Timing:** Hardware Timer 2 in 16-bit auto-reload mode (`RCAP2 = 0xF75C`) directly triggers the 12-bit SAR ADC at exactly $5.0\text{ kHz}$ ($T_s = 200\text{ }\mu\text{s}$), completely eliminating software trigger jitter (clock error: $-0.0072\%$).
- **$O(1)$ Computational Complexity:** Implemented using a recursive running-sum algorithm:
  $$S[k] = S[k-1] - x_{\text{oldest}} + x_{\text{new}}, \quad y[k] = \frac{S[k]}{50}$$
  Execution time per sample remains constant (1 addition, 1 subtraction, 1 integer division), regardless of filter length ($N = 50$).
- **Infinite Numerical Stability (No Drift):** Utilizes exact integer arithmetic, avoiding the marginal stability ($z = 1$ pole) and rounding-error drift inherent to recursive floating-point implementations.
- **Micro-Optimized Memory Placement (`idata`):**
  - The 100-byte sample buffer (`unsigned int sample[50]`) is explicitly located in **`idata`** (indirect internal data RAM, addresses `0x80`–`0xFF`), preserving scarce `data` RAM for the call stack and register banks.
- **Ultra-Lean ISR Architecture:** ADC conversion completion triggers a dedicated ISR (`interrupt 6`) that only captures the conversion register (`ADCDATA`) and asserts an event flag, deferring math to the foreground loop for deterministic interrupt latency.
- **Simultaneous Dual-DAC Output:**
  - **DAC0:** Pass-through of raw input sample (synchronous reference signal).
  - **DAC1:** Real-time filtered output ($0\text{ V}$ to $V_{\text{ref}} = 2.5\text{ V}$).

---

## 📐 System Architecture

### Processing Pipeline

```mermaid
flowchart LR
    A["Analog Input<br>0 to 2.5V (Ch. 0)"] -->|Timer 2 Overflow Trigger| B["12-bit SAR ADC<br>Fs = 5.0 kHz"]
    B -->|ADC ISR| C["Circular Buffer<br>(50 Words in idata)"]
    C -->|Running Sum Update| D["O(1) Moving Average Engine<br>Sum = Sum - Old + New"]
    B -->|Raw Pass-Through| E["DAC0: Raw Input<br>(Channel 1 - Reference)"]
    D -->|Filtered Output| F["DAC1: Filtered Signal<br>(Channel 2 - Filtered)"]
    E --> G["Oscilloscope / DSO"]
    F --> G
```

---

## 🔬 Mathematical Model & Fixed-Point DSP

### Discrete Transfer Function

The filter implements a 50-tap moving average difference equation:

$$y[k] = \frac{1}{N} \sum_{\ell=0}^{N-1} x[k-\ell] = y[k-1] + \frac{x[k] - x[k-N]}{N}, \quad N = 50$$

In the Z-domain:

$$H(z) = \frac{1}{N} \frac{1 - z^{-N}}{1 - z^{-1}}, \quad z \neq 0, 1$$

Evaluating on the unit circle $z = e^{j 2\pi f / F_s}$:

$$|H(f)| = \left| \frac{\sin(\pi f N / F_s)}{N \sin(\pi f / F_s)} \right|$$

- **DC Gain:** $\lim_{z \to 1} H(z) = 1.000\text{ V/V}$ ($0.0\text{ dB}$).
- **-3 dB Cutoff Frequency:** $f_{-3\text{dB}} \approx \frac{0.443}{N} F_s \approx \mathbf{44.3\text{ Hz}}$.
- **First Transmission Null (Notch):** $f_{\text{null}} = \frac{F_s}{N} = \frac{5000}{50} = \mathbf{100.0\text{ Hz}}$ (complete suppression of full-wave rectified $100\text{ Hz}$ mains ripple).
- **Linear Phase Group Delay:** Constant delay $\tau_g = \frac{N-1}{2} T_s = 24.5 \times 0.2\text{ ms} = \mathbf{4.90\text{ ms}}$.

---

## 📊 Verification & Bode Analysis

### Frequency Response (Bode Plot)

<div align="center">
  <a href="docs/images/00_moving_average_bode_plot.png">
    <img src="docs/images/00_moving_average_bode_plot.png" alt="Moving Average Frequency Response" width="780" />
  </a>
  <p><em>Figure 1: Analytical Frequency Response (Magnitude in dB, Linear Gain, and Phase) showing the 44.3 Hz -3dB cutoff and 100 Hz transmission nulls</em></p>
</div>

### Impulse & Step Response

<div align="center">
  <a href="docs/images/01_step_response_and_impulse.png">
    <img src="docs/images/01_step_response_and_impulse.png" alt="Impulse and Step Response" width="780" />
  </a>
  <p><em>Figure 2: Finite Impulse Response h[n] = 1/50 and Step Response reaching steady state in exactly 50 samples (10.0 ms)</em></p>
</div>

### Z-Plane Pole-Zero Constellation & Stability

<div align="center">
  <table width="100%">
    <tr>
      <td width="50%" align="center">
        <a href="docs/images/02_pole_zero_zplane.png">
          <img src="docs/images/02_pole_zero_zplane.png" alt="Z-Plane Pole Zero Plot" width="370" />
        </a>
        <br><em>Figure 3: 49 transmission zeros on the unit circle with canceled pole-zero pair at z = 1</em>
      </td>
      <td width="50%" align="center">
        <a href="docs/images/03_comparison_float_vs_fixed.png">
          <img src="docs/images/03_comparison_float_vs_fixed.png" alt="Numerical Stability Analysis" width="370" />
        </a>
        <br><em>Figure 4: Exact integer arithmetic vs floating-point accumulation drift</em>
      </td>
    </tr>
  </table>
</div>

---

## 📋 Performance Telemetry Summary

| Parameter | Specification | Analytical / Expected Value | Status |
| :--- | :--- | :---: | :---: |
| **Crystal Frequency ($F_{\text{osc}}$)** | $11.0592\text{ MHz}$ | $11,059,200\text{ Hz}$ | Nominal |
| **Sampling Rate ($F_s$)** | $5000\text{ Hz}$ ($T_s = 200\text{ }\mu\text{s}$) | $4999.64\text{ Hz}$ ($-0.0072\%$ error) | **Verified** |
| **Timer 2 Auto-Reload (`RCAP2`)** | $65536 - 2212$ | `0xF75C` ($63324$) | **Verified** |
| **Filter Length ($N$)** | $50\text{ Taps}$ (2026 Academic Requirement) | $50\text{ Words}$ in `idata` | **Verified** |
| **Cutoff Frequency ($f_{-3\text{dB}}$)** | $\approx 44.3\text{ Hz}$ | $44.3\text{ Hz}$ | **Verified** |
| **First Transmission Null** | $100.0\text{ Hz}$ ($F_s / N$) | Theoretical $-\infty\text{ dB}$ Notch | **Verified** |
| **Linear Phase Group Delay** | $24.5\text{ Samples}$ | $4.90\text{ ms}$ | **Verified** |
| **Algorithm Complexity** | $O(1)$ per sample | $1\text{ add}, 1\text{ sub}, 1\text{ div}$ | **Verified** |
| **DC Preservation Gain** | $1.000\text{ V/V}$ ($0.0\text{ dB}$) | $0.0\text{ dB}$ | **Verified** |

*For complete theoretical derivations, register mappings, and numerical stability proofs, see the [Full Verification Report](docs/MOVING_AVERAGE_VERIFICATION_REPORT.md).*

---

## 📁 Repository Structure

```text
├── project.uvproj        # Keil µVision project file (ready to build)
├── src/
│   ├── main.c               # Foreground processing loop & moving average logic
│   ├── circular_buffer.c    # O(1) circular buffer implementation in idata RAM
│   ├── circular_buffer.h    # Circular buffer struct, FILTER_LENGTH & API prototypes
│   ├── peripherals.c        # Timer 2, SAR ADC, Dual-DAC configuration & ADC ISR
│   └── peripherals.h        # SFR declarations & peripheral API prototypes
├── scripts/
│   ├── moving_average_design.py # Python DSP simulation & Bode plot generator
│   ├── generate_peripherals.py  # Peripheral code generation utility
│   └── requirements.txt         # Python dependencies
├── docs/
│   ├── images/              # High-resolution Bode plots, Z-plane & scope figures
│   └── MOVING_AVERAGE_VERIFICATION_REPORT.md # In-depth technical engineering report
├── LICENSE                  # MIT License
├── requirements.txt         # Root Python dependencies definition
├── README.md                # English Documentation
└── README.he.md             # Hebrew Documentation (עברית)
```

---

## 🛠️ Hardware & Toolchain Specifications

| Parameter | Specification |
| :--- | :--- |
| **Microcontroller** | Analog Devices ADuC841 (8052 Core, 16.78 MHz Max) |
| **Crystal Frequency** | $11.0592\text{ MHz}$ external crystal |
| **ADC** | 12-bit SAR ADC, hardware triggered by Timer 2 overflow (`ADCCON1 = 0xBA`) |
| **DAC** | Dual 12-bit voltage DACs (`DACCON = 0x1F`, $0\text{ V}$ to $V_{\text{ref}} = 2.5\text{ V}$) |
| **Compiler / IDE** | Keil C51 Compiler / µVision IDE V5 |
| **Memory Allocation** | Small model with explicit `idata` circular buffer allocation |
| **Simulation Script** | Python 3 with NumPy, SciPy & Matplotlib |

---

## 🚀 Building & Flashing

### 1. Python Simulation & Frequency Response
To verify the filter transfer function and regenerate the high-resolution frequency response figures:
```bash
pip install -r requirements.txt
python scripts/moving_average_design.py
```

### 2. Building with Keil µVision
1. Open `project.uvproj` in **Keil µVision**.
2. Select **Project -> Build Target** (or press `F7`).
3. Verify compilation: `0 Error(s), 0 Warning(s)`.
4. Flash the generated `.hex` file to the ADuC841 evaluation board via WSD (Windows Serial Downloader).
