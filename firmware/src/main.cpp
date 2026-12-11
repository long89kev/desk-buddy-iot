#include <Arduino.h>
#include <ArduinoJson.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include "relay_logic.h"
#if ROLE_YOLO && !DEMO_TELEMETRY
#include "environment_sensors.h"
static EnvironmentSensors environmentSensors(Wire);
#endif
#if __has_include("config.local.h")
#include "config.local.h"
#else
#include "config.example.h"
#endif

static constexpr size_t RADIO_MAX=240,USB_MAX=512;
static uint8_t peer[6]=
#if ROLE_YOLO
 RELAY_PEER_MAC;
#else
 YOLO_PEER_MAC;
#endif
struct Packet{uint16_t len;char data[RADIO_MAX];};
static QueueHandle_t inbox;
static bool radioReady=false;
static uint32_t lastBeat=0,lastContact=0;
static bool haveContact=false,relayState[4]={};
static char usbBuffer[USB_MAX+1];
static size_t usbUsed=0;
static bool usbDropping=false;

static void usb(JsonDocument& doc){serializeJson(doc,Serial);Serial.println();}
#if ROLE_YOLO && !DEMO_TELEMETRY
static void publishMeasurements() {
  EnvironmentSample sample;
  if (!environmentSensors.poll(sample) || (!sample.climateValid && !sample.lightValid)) return;

  StaticJsonDocument<384> frame;
  frame["v"] = 1;
  frame["type"] = "telemetry";
  frame["device"] = "desk-main";
  frame["simulated"] = false;
  JsonObject values = frame.createNestedObject("values");
  if (sample.climateValid) {
    values["temperature"] = round(sample.temperature * 10.0) / 10.0;
    values["humidity"] = round(sample.humidity * 10.0) / 10.0;
  }
  if (sample.lightValid) values["light"] = int(lroundf(sample.light));  // Relative %, not lux.
  usb(frame);
}
#endif

static bool sendRadio(JsonDocument& doc){
  if(!radioReady || measureJson(doc)>RADIO_MAX)return false;
  char bytes[RADIO_MAX];size_t size=serializeJson(doc,bytes,sizeof(bytes));
  return esp_now_send(peer,reinterpret_cast<uint8_t*>(bytes),size)==ESP_OK;
}
// Wi-Fi task callback: only copy into bounded queue. No JSON, Serial or GPIO work here.
static void received(const uint8_t* mac,const uint8_t* data,int len){
  if(!inbox || memcmp(mac,peer,6)!=0 || len<=0 || len>int(RADIO_MAX))return;
  Packet p{};p.len=uint16_t(len);memcpy(p.data,data,len);xQueueSend(inbox,&p,0);
}
static void putState(JsonDocument& doc){
  JsonObject state=doc.createNestedObject("state");
  for(int i=0;i<4;i++)state[String(i+1)]=relayState[i];
}
static void off(){for(int i=0;i<4;i++){relayWrite(i+1,false);relayState[i]=false;}}
static void beat(){
  StaticJsonDocument<384> d;d["v"]=1;d["type"]="heartbeat";
#if ROLE_YOLO
  d["device"]="desk-main";
#if DEMO_TELEMETRY
  d["simulated"]=true;
#else
  d["simulated"]=false;
#endif
  d["mac"]=WiFi.macAddress();d["radio_ready"]=radioReady;usb(d);
#else
  d["device"]="relay-s3";d["simulated"]=false;d["mac"]=WiFi.macAddress();putState(d);sendRadio(d);
#endif
}

#if ROLE_RELAY
struct Cached{char id[37];int ch;bool value;};
static Cached cache[16]{};static size_t cacheNext=0;
static bool command(JsonDocument& d){
  if(!d["id"].is<const char*>() || !d["params"]["channel"].is<int>() || d["params"]["channel"].is<bool>() || !d["params"]["value"].is<bool>())return false;
  const char* id=d["id"];size_t n=strlen(id);int ch=d["params"]["channel"];bool value=d["params"]["value"];
  if(n==0 || n>36 || ch<1 || ch>4 || strcmp(d["method"]|"","setRelay"))return false;
  bool ok=true,duplicate=false;
  for(const auto& entry:cache){if(!strcmp(entry.id,id)){duplicate=true;ok=entry.ch==ch&&entry.value==value&&relayState[ch-1]==value;break;}}
  if(!duplicate){
    relayWrite(ch,value);relayState[ch-1]=value;
    Cached& entry=cache[cacheNext++%16];strlcpy(entry.id,id,sizeof(entry.id));entry.ch=ch;entry.value=value;
  }
  StaticJsonDocument<384> ack;ack["v"]=1;ack["type"]="ack";ack["device"]="relay-s3";ack["id"]=id;ack["ok"]=ok;ack["simulated"]=false;putState(ack);
  sendRadio(ack); // GPIO application ACK, not a measurement of relay contacts/load power.
  return true;
}
#endif

static void radioPacket(const Packet& p){
  StaticJsonDocument<768> d;
  if(deserializeJson(d,p.data,p.len) || !d["v"].is<int>() || d["v"].as<int>()!=1)return;
#if ROLE_YOLO
  if(strcmp(d["device"]|"","relay-s3"))return;
  const char* type=d["type"]|"";
  if(!strcmp(type,"heartbeat") || !strcmp(type,"ack") || !strcmp(type,"telemetry"))usb(d);
#else
  if(strcmp(d["device"]|"","relay-s3"))return;
  const char* type=d["type"]|"";
  if(!strcmp(type,"ping") || (!strcmp(type,"command") && command(d))){
    lastContact=millis();haveContact=true;
  }
#endif
}

#if ROLE_YOLO
static void usbLine(){
  StaticJsonDocument<768> d;
  if(deserializeJson(d,usbBuffer,usbUsed) || !d["v"].is<int>() || d["v"].as<int>()!=1)return;
  const char* type=d["type"]|"";
  if(!strcmp(type,"ping") && !strcmp(d["device"]|"","desk-main")){
    lastContact=millis();haveContact=true;
    d["device"]="relay-s3";sendRadio(d);
  }else if(!strcmp(type,"command") && !strcmp(d["device"]|"","relay-s3") && haveContact && !elapsed(millis(),lastContact,2000)){
    sendRadio(d); // Never manufacture a relay ACK at the bridge.
  }
}
#endif

void setup(){
#if ROLE_RELAY
  initRelayOutputs();
#elif !DEMO_TELEMETRY
  environmentSensors.begin();
#endif
  Serial.begin(115200);
  WiFi.mode(WIFI_STA);WiFi.disconnect();esp_wifi_set_channel(RADIO_CHANNEL,WIFI_SECOND_CHAN_NONE);
  inbox=xQueueCreate(8,sizeof(Packet));
  bool valid=(peer[0]&1)==0;bool nonzero=false;for(uint8_t b:peer)nonzero|=b!=0;valid&=nonzero;
  if(valid && inbox && esp_now_init()==ESP_OK){
    esp_now_peer_info_t info{};memcpy(info.peer_addr,peer,6);info.channel=RADIO_CHANNEL;info.ifidx=WIFI_IF_STA;info.encrypt=false;
    if(esp_now_add_peer(&info)==ESP_OK){esp_now_register_recv_cb(received);radioReady=true;}
  }
  StaticJsonDocument<384> hello;hello["v"]=1;hello["type"]="hello";
#if ROLE_YOLO
  hello["device"]="desk-main";
#else
  hello["device"]="relay-s3";putState(hello);
#endif
  hello["mac"]=WiFi.macAddress();hello["radio_ready"]=radioReady;usb(hello);
}
void loop(){
  uint32_t now=millis();
#if ROLE_YOLO
  for(int budget=0;budget<256 && Serial.available();budget++){
    char c=char(Serial.read());
    if(c=='\n'){if(!usbDropping && usbUsed)usbLine();usbUsed=0;usbDropping=false;}
    else if(!usbDropping){if(usbUsed<USB_MAX)usbBuffer[usbUsed++]=c;else{usbUsed=0;usbDropping=true;}}
  }
#else
  if(haveContact && elapsed(now,lastContact,LINK_TIMEOUT_MS)){off();haveContact=false;beat();}
#endif
  Packet packet;for(int budget=0;inbox && budget<8 && xQueueReceive(inbox,&packet,0)==pdTRUE;budget++)radioPacket(packet);
  if(elapsed(now,lastBeat,1000)){lastBeat=now;beat();}
#if ROLE_YOLO && DEMO_TELEMETRY
  static uint32_t lastDemo=0;
  if(elapsed(now,lastDemo,2000)){
    lastDemo=now;StaticJsonDocument<384> d;d["v"]=1;d["type"]="telemetry";d["device"]="desk-main";d["simulated"]=true;
    JsonObject vals=d.createNestedObject("values");vals["temperature"]=27.0;vals["humidity"]=60.0;vals["light"]=60;vals["presence"]=true;usb(d);
  }
#elif ROLE_YOLO
  publishMeasurements();
#endif
  delay(2);
}
