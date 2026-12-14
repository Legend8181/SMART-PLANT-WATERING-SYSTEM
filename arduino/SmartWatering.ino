#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <DHT.h>

#define SOIL_PIN A0
#define RELAY_PIN 7
#define DHT_PIN 2
#define DHT_TYPE DHT11

// Calibrate these values using your own sensor and soil.
const int DRY_VALUE = 850;
const int WET_VALUE = 350;
const int MOISTURE_THRESHOLD = 40;
const bool RELAY_ACTIVE_LOW = true;
const unsigned long SAMPLE_INTERVAL_MS = 2000;

LiquidCrystal_I2C lcd(0x27, 16, 2);
DHT dht(DHT_PIN, DHT_TYPE);

bool automaticMode = true;
bool pumpOn = false;
unsigned long lastSample = 0;

void setPump(bool enabled) {
  pumpOn = enabled;
  digitalWrite(RELAY_PIN, RELAY_ACTIVE_LOW ? (enabled ? LOW : HIGH)
                                          : (enabled ? HIGH : LOW));
}

int readMoisturePercent() {
  int raw = analogRead(SOIL_PIN);
  int percent = map(raw, DRY_VALUE, WET_VALUE, 0, 100);
  return constrain(percent, 0, 100);
}

void printJson(int moisture, float temperature) {
  Serial.print("{\"moisture\":");
  Serial.print(moisture);
  Serial.print(",\"temperature\":");
  if (isnan(temperature)) Serial.print("null");
  else Serial.print(temperature, 1);
  Serial.print(",\"pump\":\"");
  Serial.print(pumpOn ? "ON" : "OFF");
  Serial.print("\",\"mode\":\"");
  Serial.print(automaticMode ? "AUTO" : "MANUAL");
  Serial.println("\"}");
}

void handleCommand(String command) {
  command.trim();
  command.toUpperCase();
  if (command == "AUTO") {
    automaticMode = true;
  } else if (command == "MANUAL") {
    automaticMode = false;
  } else if (command == "PUMP_ON" && !automaticMode) {
    setPump(true);
  } else if (command == "PUMP_OFF") {
    setPump(false);
  }
}

void setup() {
  pinMode(RELAY_PIN, OUTPUT);
  setPump(false);
  Serial.begin(9600);
  dht.begin();
  lcd.init();
  lcd.backlight();
  lcd.setCursor(0, 0);
  lcd.print("Smart Watering");
  lcd.setCursor(0, 1);
  lcd.print("Starting...");
  delay(1500);
  lcd.clear();
}

void loop() {
  while (Serial.available()) {
    String command = Serial.readStringUntil('\n');
    handleCommand(command);
  }

  if (millis() - lastSample >= SAMPLE_INTERVAL_MS) {
    lastSample = millis();
    int moisture = readMoisturePercent();
    float temperature = dht.readTemperature();

    if (automaticMode) {
      if (moisture < MOISTURE_THRESHOLD) setPump(true);
      else setPump(false);
    }

    lcd.setCursor(0, 0);
    lcd.print("Moisture: ");
    lcd.print(moisture);
    lcd.print("%   ");
    lcd.setCursor(0, 1);
    lcd.print("Pump:");
    lcd.print(pumpOn ? "ON " : "OFF");
    lcd.print(" ");
    lcd.print(automaticMode ? "AUTO  " : "MANUAL");

    printJson(moisture, temperature);
  }
}
