import serial
import time

def strip_cable(arduino_port='/dev/ttyACM0'):
    arduino = serial.Serial(arduino_port, 9600, timeout=1)
    time.sleep(2)  # Allow Arduino to initialize
    arduino.write(b'STRIP\n')  # Send command to Arduino
    response = arduino.readline().decode().strip()
    print(f"Arduino Response: {response}")
    arduino.close()

# Arduino Code (Upload separately):
"""
#include <Servo.h>
Servo strip_servo;
void setup() { 
  Serial.begin(9600);
  strip_servo.attach(9);
}
void loop() {
  if (Serial.available() > 0) {
    String cmd = Serial.readStringUntil('\n');
    if (cmd == "STRIP") {
      strip_servo.write(90);  // Rotate blade to strip
      delay(1000);
      strip_servo.write(0);   // Reset
      Serial.println("Stripping Complete");
    }
  }
}
"""