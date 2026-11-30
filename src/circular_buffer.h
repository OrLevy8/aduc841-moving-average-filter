/*
 Name: Or Levy, Daniel Rabinovitsch
 Date: 01/10/26
 File: circular_buffer.h
 */

#ifndef CIRCULAR_BUFFER_H
#define CIRCULAR_BUFFER_H

#define FILTER_LENGTH 50

struct buffer
{
    unsigned int sample[FILTER_LENGTH];
    unsigned char oldest_index;
    unsigned char length;
};

extern struct buffer idata cbuffer;

void cbuffer_reset(struct buffer *cbrptr);
unsigned int update_cbuffer(struct buffer *cbrptr, unsigned int newsample);

#endif
