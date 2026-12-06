#pragma once
// Stage 3b: the plotter's own WiFi network and HTTP API. The app joins "LabPlotter" and talks to http://192.168.4.1
//   GET  /status              -> {"state":"running","page":2,"pages":5,"progress":0.43,...}
//   GET  /cmd?do=start|pause|resume|next|cancel|home|off
//   POST /job  (multipart, field "job") -> uploads /job.bin
#include <WiFi.h>
#include <WebServer.h>
#include "job.h"

String command(String c);
bool jobActive();
static WebServer server(80);
static File upf;

static void netBegin() {
  WiFi.softAP(AP_SSID, AP_PASS);
  server.enableCORS(true);
  server.on("/status", [] { server.send(200, "application/json", command("")); });
  server.on("/cmd", [] { server.send(200, "application/json", command(server.arg("do"))); });
  server.on("/job", HTTP_POST, [] { server.send(200, "application/json", command("uploaded")); }, [] {
    HTTPUpload &u = server.upload();
    if (u.status == UPLOAD_FILE_START && !jobActive()) { jf.close(); upf = LittleFS.open("/job.bin", "w"); }
    else if (u.status == UPLOAD_FILE_WRITE && upf) upf.write(u.buf, u.currentSize);
    else if (u.status == UPLOAD_FILE_END && upf) upf.close();
  });
  server.begin();
}
