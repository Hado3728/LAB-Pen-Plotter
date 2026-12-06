#pragma once
#include "Arduino.h"
#include <vector>
#include <cstring>
inline std::vector<uint8_t>& simDisk(){ static std::vector<uint8_t> d; return d; }
struct File { size_t p = 0; bool ok = true; explicit operator bool() const {return ok;} void close(){} size_t size(){return simDisk().size();}
  size_t read(uint8_t* b, size_t n){ n = std::min(n, simDisk().size() - p); memcpy(b, simDisk().data() + p, n); p += n; return n; }
  bool seek(uint32_t q){ p = q; return q <= simDisk().size(); } size_t write(const uint8_t* b, size_t n){ simDisk().insert(simDisk().end(), b, b + n); return n; } };
struct FS { File open(const char*, const char*){return File();} bool begin(bool){return true;} }; inline FS LittleFS;
