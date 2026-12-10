#pragma once
// Copy to config.local.h. Put each named board's own Wi-Fi STA MAC here.
// s3_relay reads YOLO_PEER_MAC = Wi-Fi STA MAC of the S3 sensor/bridge board.
// yolo_uno reads RELAY_PEER_MAC = Wi-Fi STA MAC of the S3 relay board.
// All-zero defaults intentionally disable radio command handling.
#define YOLO_PEER_MAC {0,0,0,0,0,0}
#define RELAY_PEER_MAC {0,0,0,0,0,0}
#define RADIO_CHANNEL 1
// No Wi-Fi AP connection: both boards must stay on RADIO_CHANNEL.
