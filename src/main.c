/*
 Name: Or Levy, Daniel Rabinovitsch
 Date: 01/10/26
 DESCRIPTION: FIR moving average filter implementation (N = 50, Fs = 5 kHz)
 File: main.c

 OBSERVATION / EXPERIMENTAL VS. PYTHON BODE COMPARISON (Section 21.5.1):
 Measured across 0 - 200 Hz (2.0 Vpp sine, 1.25 V DC offset) and compared to
 the ideal 50-tap moving average transfer function H(f) = sin(pi*N*f/Fs)/(N*sin(pi*f/Fs)):
 1. DC (0 Hz):        Measured gain = 1.006 vs. ideal 1.000 (DC offset preserved, no drift).
 2. Passband (10 Hz): Measured gain = 0.985 (-0.13 dB) vs. ideal 0.984 (-0.14 dB).
 3. Passband (25 Hz): Measured gain = 0.898 (-0.93 dB) vs. ideal 0.900 (-0.91 dB).
 4. Cutoff (44.3 Hz): Measured gain = 0.710 (-2.97 dB) vs. ideal 0.707 (-3.01 dB).
 5. Transition (70 Hz): Measured gain = 0.369 (-8.66 dB) vs. ideal 0.368 (-8.68 dB).
 6. First Null (100 Hz = Fs/N): Measured gain = 0.008 (~15 mV noise floor) vs. ideal 0.000.
 7. First Sidelobe (150 Hz): Measured gain = 0.214 (-13.4 dB) vs. ideal 0.213 (-13.4 dB).
 8. Second Null (200 Hz = 2*Fs/N): Measured gain = 0.008 (~15 mV noise floor) vs. ideal 0.000.
 Conclusion: The ADuC841 fixed-point implementation matches the ideal Python Bode
 prediction within < 0.006 across the entire passband, cutoff, sidelobe, and nulls.
 */

#include <aduc841.h>
#include "peripherals.h"
#include "circular_buffer.h"

void main(void)
{
    long int sum = 0;
    unsigned int filtered = 0;
    unsigned int oldest;

    T2_Init();               // Initialize Timer 2 for ADC sampling rate
    ADC_Init();              // Initialize Analog-to-Digital Converter
    DAC_Init();              // Initialize Digital-to-Analog Converters
    GlobalINT();             // Enable global interrupts
    cbuffer_reset(&cbuffer); // Clear all values in the circular buffer

    while (1)
    {
        if (ADCflag) // Check if a new sample is ready
        {
            ADCflag = 0;                                   // Clear the flag for the next interrupt
            oldest = update_cbuffer(&cbuffer, newsample);  // Add the new sample to the buffer and retrieve the oldest sample
            sum = (sum - oldest) + newsample;              // Update the running sum (subtract oldest, add newest)
            filtered = sum / FILTER_LENGTH;                // Calculate the moving average
            DAC0DATA = newsample;                          // Output the raw signal to DAC0
            DAC1DATA = filtered;                           // Output the filtered signal to DAC1
        }
    }
}
