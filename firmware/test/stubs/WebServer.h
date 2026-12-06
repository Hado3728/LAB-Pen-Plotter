#pragma once
#include <functional>
#include "Arduino.h"
enum HTTPMethod { HTTP_ANY, HTTP_POST }; enum { UPLOAD_FILE_START, UPLOAD_FILE_WRITE, UPLOAD_FILE_END };
struct HTTPUpload { int status; uint8_t* buf; size_t currentSize; };
struct WebServer { WebServer(int){} void enableCORS(bool){} void on(const char*, std::function<void()>){} void on(const char*, HTTPMethod, std::function<void()>, std::function<void()>){}
  void send(int, const char*, const String&){} String arg(const char*){return "";} HTTPUpload& upload(){static HTTPUpload u; return u;} void begin(){} void handleClient(){} };
