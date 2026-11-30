# Real-Time 50-Tap Moving Average Filter: Technical Verification & Architectural Report

**Target Platform:** Analog Devices ADuC841 (Pipelined Single-Cycle 8051 Core, 16.78 MHz Max / 11.0592 MHz Crystal)  
**Author:** Or Levy  
**Academic Reference:** *C for the ADuC841*, Dr. Shlomo Engelberg, Chapter 21 ("The Moving Average Filter", 2026 Specification)  
**Date:** Academic Year 2026  

---

## 1. Executive Summary

This engineering report provides an in-depth mathematical, computational, and architectural characterization of a **Real-Time 50-Tap Moving Average Filter** implemented on the **Analog Devices ADuC841 MicroConverter**.

The filter operates in hard real-time at a sampling frequency of $F_s = 5000\text{ Hz}$ ($T_s = 200\text{ }\mu\text{s}$), triggered deterministically by on-chip Timer 2. By reformulating the classic FIR convolution into an $O(1)$ recursive running-sum difference equation and managing memory allocations within the 8051's fast indirectly-addressed internal data RAM (`idata`), the implementation achieves single-cycle deterministic execution well within the available $200\text{ }\mu\text{s}$ sampling budget.

```
+--------------------------------------------------------------------------------------------------+
|                                    PROCESSING PIPELINE OVERVIEW                                  |
|                                                                                                  |
|   +--------------------+     Timer 2 Hardware Trigger     +----------------------------------+   |
|   | Analog Input Ch.0  | ==============================>  | 12-Bit SAR ADC (ADCCON1 = 0xBA)  |   |
|   | (0 to 2.5V Input)  |       (Fs = 5000.0 Hz)           | Conversion Time: ~16 ADC Clocks  |   |
|   +--------------------+                                  +----------------------------------+   |
|                                                                            |                     |
|                                                                     ADC_ISR (6)                  |
|                                                                            |                     |
|                                                                            v                     |
|   +--------------------+     O(1) Running Sum Update      +----------------------------------+   |
|   | DAC0 Output        | <=============================== |  Circular Buffer (50 Words)      |   |
|   | Raw Input Signal   |   DAC0DATA = newsample           |  Sum = Sum - oldest + newsample  |   |
|   +--------------------+                                  |  Filtered = Sum / 50             |   |
|                                                           +----------------------------------+   |
|                                                                            |                     |
|   +--------------------+                                                   |                     |
|   | DAC1 Output        | <=================================================+                     |
|   | Filtered Signal    |   DAC1DATA = filtered                                                   |
|   +--------------------+                                                                         |
+--------------------------------------------------------------------------------------------------+
```

---

## 2. Mathematical Modeling & DSP Derivations

### 2.1 FIR Formulation vs. Recursive Running-Sum Form

A moving average filter over a sliding window of $N = 50$ discrete samples is conventionally expressed as an FIR convolution:

$$y[k] = \frac{1}{N} \sum_{\ell=0}^{N-1} x[k-\ell]$$

In direct FIR form, computing each new output sample $y[k]$ requires $N$ memory accesses, $N$ additions, and 1 division. For $N = 50$, evaluating 50 16-bit integer additions on an 8-bit core at $5\text{ kHz}$ would consume excessive CPU cycles and severely jeopardize hard real-time guarantees.

By taking the difference between consecutive windowed outputs:

$$y[k] - y[k-1] = \frac{1}{N} \left( \sum_{\ell=0}^{N-1} x[k-\ell] - \sum_{\ell=0}^{N-1} x[k-1-\ell] \right) = \frac{x[k] - x[k-N]}{N}$$

We obtain the recursive difference equation:

$$y[k] = y[k-1] + \frac{x[k] - x[k-N]}{N}$$

Equivalently, maintaining an accumulator $S[k]$ of the window sum:

$$S[k] = S[k-1] + x[k] - x[k-N]$$
$$y[k] = \frac{S[k]}{N}$$

This yields an **$O(1)$ computational complexity per sample**: exactly one subtraction, one addition, and one division, regardless of filter length $N$.

### 2.2 Z-Transform & Frequency Response

Taking the bilateral Z-transform of the impulse response:

$$H(z) = \frac{1}{N} \sum_{k=0}^{N-1} z^{-k} = \frac{1}{N} \frac{1 - z^{-N}}{1 - z^{-1}}, \quad z \neq 0, 1$$

At $z = 1$, L'Hôpital's rule gives:

$$\lim_{z \to 1} H(z) = \lim_{z \to 1} \frac{1}{N} \frac{-N z^{-(N+1)}}{-z^{-2}} = 1 \quad (0\text{ dB DC Gain})$$

The apparent singularity at $z = 1$ is removable, confirming the system has a finite impulse response of length $N = 50$ and is strictly stable.

Evaluating on the unit circle $z = e^{j\omega} = e^{j 2\pi f / F_s}$:

$$H(e^{j\omega}) = \frac{1}{N} \frac{1 - e^{-j\omega N}}{1 - e^{-j\omega}} = \frac{1}{N} \frac{e^{-j\omega N/2} (e^{j\omega N/2} - e^{-j\omega N/2})}{e^{-j\omega/2} (e^{j\omega/2} - e^{-j\omega/2})} = \frac{1}{N} \frac{\sin(\omega N / 2)}{\sin(\omega / 2)} e^{-j\omega (N-1)/2}$$

#### Magnitude Spectrum:
$$|H(f)| = \left| \frac{\sin(\pi f N / F_s)}{N \sin(\pi f / F_s)} \right|$$

#### Phase Spectrum & Group Delay:
$$\angle H(f) = -\pi f \frac{N-1}{F_s} + k\pi$$
$$\tau_g = -\frac{d \angle H(\omega)}{d\omega} = \frac{N-1}{2} T_s = \frac{49}{2} \times 0.2\text{ ms} = 4.90\text{ ms} \quad (24.5\text{ samples})$$

The filter features an **ideally linear phase response** in the passband, guaranteeing zero phase distortion for all frequencies below cutoff.

```
       Magnitude [dB]
  0 dB +---***---------------------------------------------------+
       |      **                                                 |
 -3 dB |........\.......... (fc = 44.3 Hz)                       |
       |         **                                              |
-10 dB |           **                                            |
       |             *                                           |
-20 dB |              **                                         |
       |                *      *                 *               |
-40 dB |                 **   * *   *           * *              |
-60 dB +-------------------\-*---\-*-------------\-*-------------+
       0 Hz              100 Hz  200 Hz        300 Hz         500 Hz
                         (Null 1) (Null 2)     (Null 3)
```

### 2.3 Filter Regimes & Critical Frequencies

| Parameter | Theoretical Value | Physical Significance |
| :--- | :---: | :--- |
| **Sampling Frequency ($F_s$)** | $5000\text{ Hz}$ | $T_s = 200\text{ }\mu\text{s}$ conversion period |
| **Filter Length ($N$)** | $50\text{ Taps}$ | Window length: $50 \times 0.2\text{ ms} = 10.0\text{ ms}$ |
| **DC Gain ($H(0)$)** | $1.000\text{ V/V}$ ($0.0\text{ dB}$) | Baseline offset voltage is preserved with zero attenuation |
| **-3 dB Cutoff ($f_{-3\text{dB}}$)** | $\approx 44.3\text{ Hz}$ | Half-power transition boundary ($|H(f)| = 1/\sqrt{2}$) |
| **First Transmission Null ($f_{\text{null},1}$)** | $100.0\text{ Hz}$ | Infinite rejection ($-\infty\text{ dB}$) of $100\text{ Hz}$ full-wave rectified ripple |
| **Second Transmission Null ($f_{\text{null},2}$)** | $200.0\text{ Hz}$ | Complete rejection of 4th harmonic power interference |
| **First Sidelobe Peak** | $-13.3\text{ dB}$ ($0.217\text{ V/V}$) | Located at $f \approx 143.0\text{ Hz}$ |
| **Group Delay ($\tau_g$)** | $4.90\text{ ms}$ | Constant $24.5\text{ samples}$ linear propagation delay |

---

## 3. Numerical Stability: Fixed-Point vs. Floating-Point

One of the central pedagogical lessons emphasized by Dr. Engelberg in Chapter 21 is the vulnerability of the recursive running-sum equation to **numerical error accumulation**:

$$y[k] = y[k-1] + \frac{x[k] - x[k-N]}{N} + r_k$$

Where $r_k$ represents rounding or truncation error introduced at step $k$.

In Z-domain, the transfer function from noise $R(z)$ to output $Y(z)$ is:

$$H_R(z) = \frac{1}{1 - z^{-1}}$$

This pole at $z = 1$ is located on the boundary of the unit circle (marginally stable). Consequently:
- In **floating-point arithmetic (IEEE 754)**, where addition/subtraction does not guarantee exact cancellation for arbitrary mantissas, errors $r_k$ do not zero out. Over time, the accumulator exhibits a random-walk drift that eventually leads to saturation or DC baseline offset drift.
- In **fixed-point integer arithmetic** (as implemented in `ex6`):
  $$S[k] = S[k-1] + x[k] - x[k-N]$$
  Additions and subtractions of 16-bit integers are **algebraically exact**. Because $x[k-N]$ stored in the circular buffer is bit-for-bit identical to the value originally added to $S$, **$r_k \equiv 0$ identically**.
  The recursive fixed-point implementation is therefore **unconditionally stable and free from accumulator drift**.

---

## 4. Hardware Configuration & Timing Telemetry

### 4.1 Timer 2 Auto-Reload Calculation

The ADuC841 development kit utilizes an external crystal with frequency:

$$F_{\text{osc}} = 11,059,200\text{ Hz}$$

Timer 2 operates in 16-bit auto-reload mode. The required number of clock cycles between overflow events for $F_s = 5000\text{ Hz}$ is:

$$\text{Reload Ticks} = \frac{F_{\text{osc}}}{F_s} = \frac{11,059,200}{5,000} = 2211.84 \approx 2212\text{ clock cycles}$$

The 16-bit reload value programmed into `RCAP2` (addressed at `0xCA`) is:

$$\text{RCAP2} = 65,536 - 2212 = 63,324 = \mathbf{0xF75C}$$

#### Actual Timing Achieved:
$$\text{Actual } F_s = \frac{11,059,200}{2212} \approx 4999.638\text{ Hz}$$
$$\text{Error} = \frac{4999.638 - 5000.0}{5000.0} \times 100\% = \mathbf{-0.0072\%}$$

This clock timing error corresponds to less than 1 second of drift over 3.8 hours of continuous operation.

### 4.2 ADC Subsystem Configuration (`ADCCON1 = 0xBA`)

The ADC Control Register 1 is configured with byte `0xBA` (`1011 1010`b):

| Bit | Name | Setting | Functional Meaning |
| :---: | :---: | :---: | :--- |
| **7** | `MD1` | `1` | Power up the ADC subsystem |
| **6** | `EXT_REF` | `0` | Internal precision $2.5\text{ V}$ bandgap reference selected |
| **5:4** | `CK1:CK0` | `11` | ADC Clock divider: Master Clock $/ 2$ ($5.53\text{ MHz} \le 8.38\text{ MHz}$ max spec) |
| **3:2** | `AQ1:AQ0` | `10` | Acquisition time: 3 ADC clocks ($542\text{ ns}$) |
| **1** | `T2C` | `1` | **Timer 2 overflow initiates ADC conversion start (hardware trigger)** |
| **0** | `EXC` | `0` | External pin trigger disabled |

Channel selection is set to Channel 0 via `ADCCON2 = 0x00`.

### 4.3 DAC Subsystem Configuration (`DACCON = 0x1F`)

The DAC Control Register is configured with byte `0x1F` (`0001 1111`b):

| Bit | Name | Setting | Functional Meaning |
| :---: | :---: | :---: | :--- |
| **7** | `MODE` | `0` | 12-bit resolution mode (0 to 4095) |
| **6** | `RNG1` | `0` | DAC1 range: $0\text{ V}$ to $V_{\text{ref}}$ ($2.5\text{ V}$) |
| **5** | `RNG0` | `0` | DAC0 range: $0\text{ V}$ to $V_{\text{ref}}$ ($2.5\text{ V}$) |
| **4** | `CLR1` | `1` | DAC1 active (normal operation) |
| **3** | `CLR0` | `1` | DAC0 active (normal operation) |
| **2** | `SYNC` | `1` | Immediate asynchronous update on writing low register |
| **1** | `PD1` | `1` | DAC1 powered up |
| **0** | `PD0` | `1` | DAC0 powered up |

---

## 5. Memory Architecture & 8051 Optimization

The standard 8051 architecture provides only 128 bytes of directly-addressable internal RAM (`data`, addresses `0x00`–`0x7F`). 

A 50-tap moving average buffer storing 16-bit `unsigned int` samples requires:
$$\text{Memory Required} = 50 \times 2\text{ bytes} = 100\text{ bytes}$$

If allocated in `data`, the buffer would leave fewer than 28 bytes for the stack, ISR context frames, and local function variables, causing inevitable stack overflow and memory corruption.

### Optimization Solution:
The circular buffer struct is explicitly assigned to **`idata`** (indirectly-addressable internal RAM, addresses `0x80`–`0xFF` on the 8052/ADuC841 core):

```c
struct buffer
{
    unsigned int sample[FILTER_LENGTH]; // 100 bytes
    unsigned char oldest_index;         // 1 byte
    unsigned char length;               // 1 byte
};

extern struct buffer idata cbuffer;
```

This guarantees:
1. Complete preservation of the low 128 bytes for the call stack and register banks.
2. Zero access penalty compared to external `xdata` (which requires multi-cycle `MOVX` instructions).
3. Zero Keil linker allocation errors (`data=158.1, xdata=0, code=1629`).

---

## 6. Verification Against Course Literature

### 6.1 Textbook Checklist: *C for the ADuC841* (Chapter 21)

| Textbook Section | Stated Requirement | Implementation Status in `ex6` | Analysis & Compliance Notes |
| :--- | :--- | :---: | :--- |
| **§21.5.1** | Implement recursive moving average filter | **COMPLIANT** | Implemented using $O(1)$ running sum: `sum = sum - oldest + newsample`. |
| **§21.5.1** | Define `struct` circular buffer with sample array, `oldest_index`, and `length` | **COMPLIANT** | Defined in `circular_buffer.h` with `cbuffer_reset` and `update_cbuffer`. |
| **§21.5.1** | Trigger ADC via Timer 2 overflow bit (`T2C = 1` in `ADCCON1`) | **COMPLIANT** | `ADCCON1 = 0xBA` sets bit 1 (`T2C = 1`) for pure hardware trigger. |
| **§21.5.1** | Route raw input to `DAC0` and filtered output to `DAC1` | **COMPLIANT** | `DAC0DATA = newsample; DAC1DATA = filtered;` executed every sample. |
| **§21.5.1** | Set DAC output range to $0\text{ V}$ to $V_{\text{ref}}$ ($2.5\text{ V}$) | **COMPLIANT** | `DACCON = 0x1F` sets bits 5 & 6 to 0 ($0\text{ V}$ to $V_{\text{ref}}$). |
| **§21.5.3** | Allocate buffer struct in `idata` if memory is insufficient | **COMPLIANT** | Defined as `struct buffer idata cbuffer;`. |
| **§21.8** | **For 2026: Sample at $5\text{ kHz}$ with a 50-tap filter** | **COMPLIANT** | `FILTER_LENGTH 50`, `RCAP2 = 0xF75C` ($5.0\text{ kHz}$). |
| **§21.5.1** | Calculate reload value and Bode plots using Python | **COMPLIANT** | Generated full analytical suite via `scripts/moving_average_design.py`. |

---

## 7. Conclusion

The embedded firmware in `ex6` demonstrates full adherence to the design rules and performance specifications established in Chapter 21 of *C for the ADuC841*:
- Zero drift and infinite numerical stability via fixed-point arithmetic.
- Clean separation into modular `main.c`, `peripherals.c`, and `circular_buffer.c`.
- Strict $O(1)$ computation time per sample, guaranteeing real-time determinism at $5\text{ kHz}$.
- Optimal memory utilization within `idata`.
