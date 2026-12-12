/*
 * Wearable heat stroke detection and cooling helmet - Arduino Uno firmware.
 *
 * Re-implementation of the control system described in the paper "Development of a
 * wearable heat Stroke detection and controlling system". See the README for what comes
 * from the paper and what was added here.
 *
 * Libraries: OneWire, DallasTemperature. Bluetooth: HC-05 at 9600 baud.
 *
 * Research prototype. Not a medical device.
 */
#include <DallasTemperature.h>
#include <OneWire.h>
#include <SoftwareSerial.h>

// Pins. A0, D7 and D8 follow the paper's circuit diagram. The diagram does not show the
// buzzer or the HC-05, so D9, D10 and D11 are choices made here.
const uint8_t PIN_SENSOR = A0;   // DS18B20 data, with a 4.7 kOhm pull-up to 5 V
const uint8_t PIN_RELAY = 7;     // switches the 12 V Peltier supply
const uint8_t PIN_VIBRATOR = 8;
const uint8_t PIN_BUZZER = 9;
const uint8_t PIN_BT_RX = 10;    // <- HC-05 TX
const uint8_t PIN_BT_TX = 11;    // -> HC-05 RX, through a voltage divider (3.3 V logic)

// Many relay boards switch on when the input is LOW. Change this to LOW for those.
const uint8_t RELAY_ON = HIGH;

// Control constants from the paper.
const float SETPOINT_C = 38.0;
const float KP = 0.00206812507453938;
const float KI = 0.0339782106923304;
const float KD = 3.14697363162208e-05;

// Added here.
const float HYSTERESIS_C = 0.1;      // cooling stops at or below SETPOINT_C - HYSTERESIS_C
const float VALID_MIN_C = 10.0;      // readings outside this range are sensor faults
const float VALID_MAX_C = 60.0;      // (disconnected = -127 C, power-on default = 85 C)
const unsigned long SAMPLE_MS = 1000;

OneWire oneWire(PIN_SENSOR);
DallasTemperature sensors(&oneWire);
SoftwareSerial bluetooth(PIN_BT_RX, PIN_BT_TX);

bool cooling = false;
bool hasPrevious = false;
float integral = 0.0;
float previousError = 0.0;
unsigned long lastSample = 0;

// PID with a positive output when the temperature is above the set point (cooling demand).
// Output is limited to 0..1 and the integral stops growing while the output is saturated.
float updatePid(float temperature, float dt) {
  const float error = temperature - SETPOINT_C;
  const float derivative = hasPrevious ? (error - previousError) / dt : 0.0;
  const float candidate = max(0.0, integral + error * dt);
  const float raw = KP * error + KI * candidate + KD * derivative;
  if (raw <= 1.0 || error < 0.0) integral = candidate;
  previousError = error;
  hasPrevious = true;
  return constrain(raw, 0.0, 1.0);
}

void setCooling(bool on) {
  cooling = on;
  digitalWrite(PIN_RELAY, on ? RELAY_ON : !RELAY_ON);
  digitalWrite(PIN_VIBRATOR, on ? HIGH : LOW);
  digitalWrite(PIN_BUZZER, on ? HIGH : LOW);
}

// One line per sample: temperature,pid_output,cooling,status
void report(Stream &out, float temperature, float pid, bool ok) {
  out.print(temperature, 2);
  out.print(',');
  out.print(pid, 4);
  out.print(',');
  out.print(cooling ? 1 : 0);
  out.print(',');
  out.println(ok ? F("OK") : F("SENSOR_FAULT"));
}

void setup() {
  // Set the off level before enabling the output so the relay does not click on at boot.
  digitalWrite(PIN_RELAY, !RELAY_ON);
  pinMode(PIN_RELAY, OUTPUT);
  pinMode(PIN_VIBRATOR, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);
  setCooling(false);
  Serial.begin(9600);
  bluetooth.begin(9600);
  sensors.begin();
}

void loop() {
  const unsigned long now = millis();
  if (now - lastSample < SAMPLE_MS) return;
  const float dt = (now - lastSample) / 1000.0;
  lastSample = now;

  sensors.requestTemperatures();
  const float temperature = sensors.getTempCByIndex(0);
  const bool ok = temperature >= VALID_MIN_C && temperature <= VALID_MAX_C;
  float pid = 0.0;

  if (ok) {
    pid = updatePid(temperature, dt);
    // As in the paper, the 38 C comparison decides whether the relay closes.
    if (temperature > SETPOINT_C) {
      setCooling(true);
    } else if (temperature <= SETPOINT_C - HYSTERESIS_C) {
      setCooling(false);
    }
  } else {
    setCooling(false);  // never cool without a valid reading
    integral = 0.0;
    hasPrevious = false;
  }

  report(Serial, temperature, pid, ok);
  report(bluetooth, temperature, pid, ok);
}
