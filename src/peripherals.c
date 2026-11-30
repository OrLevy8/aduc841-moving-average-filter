/*
 Name: Or Levy, Daniel Rabinovitsch
 Date: 01/10/26
 File: peripherals.c
 */

#include <aduc841.h>
#include "peripherals.h"

bit ADCflag = 0;
unsigned int newsample = 0;

void T2_Init(void)
{
    TR2 = 1;        // Turn on Timer 2
    RCAP2 = 0xF75C; // Set Timer 2 auto-reload value for 5 kHz
}

void ADC_Init(void) // ADC ON
{
    ADCCON1 = 0xBA; // Power up, int. ref, clk/2, 3 acq. cycles, Timer 2 trigger
    ADCCON2 = 0x00; // Select ADC Channel 0
    EADC = 1;       // Enable ADC interrupt
}

void DAC_Init(void) // DAC0 and DAC1 ON
{
    DACCON = 0x1F;  // 12-bit mode, 0-Vref range, both DACs powered and enabled
}

void GlobalINT(void) // Global Interrupt
{
    EA = 1; // Enable interrupts globally
}

void ADC_ISR(void) interrupt 6 // ADC ISR
{
    newsample = ADCDATA;    // Read the 12-bit ADC data via sfr16
    ADCflag = 1;            // Set flag to process data in the main loop
}
