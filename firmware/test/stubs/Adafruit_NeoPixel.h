#pragma once
#include <cstdint>
struct Adafruit_NeoPixel { Adafruit_NeoPixel(uint16_t, int16_t, int=0){} void begin(){} void fill(uint32_t=0){} void show(){} void clear(){}
 void setPixelColor(uint16_t, uint32_t){} static uint32_t Color(uint8_t,uint8_t,uint8_t){return 0;} };
