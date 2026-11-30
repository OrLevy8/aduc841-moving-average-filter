/*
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
