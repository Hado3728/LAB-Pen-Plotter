#pragma once
#include "Arduino.h"
struct TMC2209Stepper { TMC2209Stepper(Stream*, float, uint8_t){} void begin(){} void toff(uint8_t){} void rms_current(uint16_t){} uint16_t rms_current(){return 0;}
 void microsteps(uint16_t){} void pwm_autoscale(bool){} void en_spreadCycle(bool){} void I_scale_analog(bool){} uint8_t test_connection(){return 0;} uint32_t GSTAT(){return 0;} void GSTAT(uint32_t){} };
