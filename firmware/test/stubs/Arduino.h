#pragma once
// host-side stand-ins for the ESP32 Arduino core, enough for a type/syntax check
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <string>
#include <algorithm>
using std::min; using std::max;
typedef long int32x;               // emulate ESP32: int32_t is 'long' there
struct String : std::string { using std::string::string; String(const std::string&s):std::string(s){} String(const char*s=""):std::string(s){}
  void trim(){} void toLowerCase(){} bool startsWith(const char*)const{return true;} String substring(size_t a)const{return String(std::string::substr(a));}
  long toInt()const{return atol(c_str());} bool operator==(const char*o)const{return std::string(*this)==o;} };
inline String operator+(const char*a,const String&b){return String(std::string(a)+b);}
struct Stream { int available(){return 0;} String readStringUntil(char){return "";} void println(const String&){} void println(const char*){}
  template<class...A> void printf(const char*, A...){} size_t readBytes(uint8_t*, size_t n){return n;} };
struct HardwareSerial : Stream { void begin(long, int=0, int=-1, int=-1){} };
extern HardwareSerial Serial, Serial1;
#define SERIAL_8N1 0
#define HIGH 1
#define LOW 0
#define OUTPUT 1
#define INPUT 0
#define IRAM_ATTR
#define GPIO_OUT_W1TS_REG 0
#define GPIO_OUT_W1TC_REG 1
#define REG_WRITE(r,v) ((void)(r),(void)(v))
#define constrain(amt,low,high) ((amt)<(low)?(low):((amt)>(high)?(high):(amt)))
void pinMode(int,int); void digitalWrite(int,int); int digitalRead(int); int analogRead(int); void delayMicroseconds(unsigned);
void analogReadResolution(int); void delay(uint32_t); uint32_t millis();

#include <deque>
#include <vector>
#include <cstring>
#include <stdexcept>
typedef std::deque<std::vector<uint8_t>>* QueueHandle_t; typedef uint32_t TickType_t; typedef int BaseType_t; typedef unsigned UBaseType_t;
#define portMAX_DELAY 0xffffffff
#define pdTRUE 1
struct QueueEmpty {};
inline int& qsz(){static int s; return s;}
inline QueueHandle_t xQueueCreate(int, int sz){ qsz() = sz; return new std::deque<std::vector<uint8_t>>(); }
inline BaseType_t xQueueSend(QueueHandle_t q, const void* p, TickType_t){ q->emplace_back((const uint8_t*)p, (const uint8_t*)p + qsz()); return 1; }
inline BaseType_t xQueueReceive(QueueHandle_t q, void* p, TickType_t){ if(q->empty()) throw QueueEmpty(); memcpy(p, q->front().data(), qsz()); q->pop_front(); return 1; }
inline BaseType_t xQueuePeek(QueueHandle_t q, void* p, TickType_t){ if(q->empty()) return 0; memcpy(p, q->front().data(), qsz()); return 1; }
inline UBaseType_t uxQueueMessagesWaiting(QueueHandle_t q){ return q->size(); }
inline UBaseType_t uxQueueSpacesAvailable(QueueHandle_t q){ return 64 - q->size(); }
inline BaseType_t xQueueReset(QueueHandle_t q){ q->clear(); return 1; }
extern void simTick1ms();
inline void vTaskDelayUntil(TickType_t* t, TickType_t n){ for (TickType_t i=0;i<n;i++) simTick1ms(); *t += n; }
inline void vTaskDelay(TickType_t n){ for (TickType_t i=0;i<n;i++) simTick1ms(); }
inline TickType_t xTaskGetTickCount(){ return 0; }
inline BaseType_t xTaskCreatePinnedToCore(void(*)(void*), const char*, uint32_t, void*, UBaseType_t, void*, int){ return 1; }
struct hw_timer_t; inline hw_timer_t* timerBegin(uint8_t, uint16_t, bool){return nullptr;} inline void timerAttachInterrupt(hw_timer_t*, void(*)(), bool){}
inline void timerAlarmWrite(hw_timer_t*, uint64_t, bool){} inline void timerAlarmEnable(hw_timer_t*){}
