"""
Name: Or Levy, Daniel Rabinovitsch
Date: 01/10/26
File: generate_peripherals.py
Generates peripherals.c and peripherals.h for ADuC841 (Lab 6) and plots
the theoretical Bode plot of the 50-tap moving average filter at 5 kHz.
Usage: python generate_peripherals.py
Timer 2 reload calculation:
    reload = 65536 - round(Fosc / ADC_sample_rate)
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import freqz

FOSC = 11059200
ADC_SAMPLE_RATE = 5000
FILTER_LENGTH = 50


def generate_files():
    reload_val = 65536 - round(FOSC / ADC_SAMPLE_RATE)

    c_code = f"""/*
 Name: Or Levy, Daniel Rabinovitsch
 Date: 01/10/26
 File: peripherals.c
 */

#include <aduc841.h>
#include "peripherals.h"

bit ADCflag = 0;
unsigned int newsample = 0;

void T2_Init(void)
{{
    TR2 = 1;        // Turn on Timer 2
    RCAP2 = 0x{reload_val:04X}; // Set Timer 2 auto-reload value for {ADC_SAMPLE_RATE // 1000} kHz
}}

void ADC_Init(void) // ADC ON
{{
    ADCCON1 = 0xBA; // Power up, int. ref, clk/2, 3 acq. cycles, Timer 2 trigger
    ADCCON2 = 0x00; // Select ADC Channel 0
    EADC = 1;       // Enable ADC interrupt
}}

void DAC_Init(void) // DAC0 and DAC1 ON
{{
    DACCON = 0x1F;  // 12-bit mode, 0-Vref range, both DACs powered and enabled
}}

void GlobalINT(void) // Global Interrupt
{{
    EA = 1; // Enable interrupts globally
}}

void ADC_ISR(void) interrupt 6 // ADC ISR
{{
    newsample = ADCDATA;    // Read the 12-bit ADC data via sfr16
    ADCflag = 1;            // Set flag to process data in the main loop
}}
"""

    h_code = """/*
 Name: Or Levy, Daniel Rabinovitsch
 Date: 01/10/26
 File: peripherals.h
 */

#ifndef PERIPHERALS_H
#define PERIPHERALS_H

sfr16 ADCDATA = 0xD9;  // 16-bit SFR definition for ADC data
sfr16 DAC0DATA = 0xF9; // 16-bit SFR definition for DAC0
sfr16 DAC1DATA = 0xFB; // 16-bit SFR definition for DAC1
sfr16 RCAP2 = 0xCA;    // 16-bit SFR definition for Timer 2 Reload

void T2_Init(void);
void ADC_Init(void);
void DAC_Init(void);
void GlobalINT(void);

extern bit ADCflag;
extern unsigned int newsample;

#endif
"""

    with open("peripherals.c", "w", encoding="utf-8") as f:
        f.write(c_code)

    with open("peripherals.h", "w", encoding="utf-8") as f:
        f.write(h_code)

    print(f"Timer 2 reload value for {ADC_SAMPLE_RATE} Hz: 0x{reload_val:04X}")
    print("Files 'peripherals.c' and 'peripherals.h' generated successfully!")


def plot_bode(save_path="moving_avg_bode.png", show=True):
    b = np.ones(FILTER_LENGTH) / FILTER_LENGTH
    w, H = freqz(b, worN=4096, fs=ADC_SAMPLE_RATE)

    mag_db = 20.0 * np.log10(np.maximum(np.abs(H), 1e-6))
    phase_deg = np.degrees(np.angle(H))

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 6), sharex=True)

    ax1.plot(w, mag_db, color="blue", linewidth=1.6, label=f"{FILTER_LENGTH}-Tap Moving Average")
    ax1.axhline(-3.01, color="green", linestyle="--", alpha=0.8, label="-3 dB Cutoff (~44.3 Hz)")
    ax1.axvline(ADC_SAMPLE_RATE / FILTER_LENGTH, color="red", linestyle=":", alpha=0.8, label="First Null (100 Hz)")
    ax1.set_xlim(0, 300)
    ax1.set_ylim(-60, 5)
    ax1.set_ylabel("Magnitude (dB)")
    ax1.set_title(f"Bode Plot: {FILTER_LENGTH}-Tap Moving Average Filter (Fs = {ADC_SAMPLE_RATE} Hz)")
    ax1.grid(True, linestyle="--", alpha=0.6)
    ax1.legend(loc="upper right")

    ax2.plot(w, phase_deg, color="darkorange", linewidth=1.6)
    ax2.set_xlim(0, 300)
    ax2.set_xlabel("Frequency (Hz)")
    ax2.set_ylabel("Phase (deg)")
    ax2.grid(True, linestyle="--", alpha=0.6)

    plt.tight_layout()
    plt.savefig(save_path, dpi=150)
    print(f"Bode plot saved to '{save_path}'.")
    if show:
        plt.show()
    plt.close(fig)


if __name__ == "__main__":
    generate_files()
    plot_bode()
