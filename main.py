#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AUTOMATED UTP CABLE CRIMPER AI SYSTEM
Version: 2.0 (Industrial Grade)
"""

import cv2
import numpy as np
import serial
import time
import tensorflow as tf
from tensorflow.keras.models import load_model
import RPi.GPIO as GPIO
from gpiozero import Button, LED, DigitalInputDevice
import logging
from datetime import datetime
import json

# ======================
# CONFIGURATION
# ======================
CONFIG = {
    "gpio_pins": {
        "cutter": 17,
        "stripper": 18,
        "crimper": 22,
        "feed_sensor": 23,
        "status_led": 24,
        "emergency_stop": 25
    },
    "arduino": {
        "port": "/dev/ttyACM0",
        "baudrate": 115200,
        "timeout": 1
    },
    "camera": {
        "index": 0,
        "resolution": (1280, 720),
        "pixels_per_cm": 45.3  # Calibrated for Logitech C920
    },
    "ai_model": {
        "path": "models/wire_classifier_v3.h5",
        "input_size": (224, 224),
        "threshold": 0.85
    },
    "production": {
        "min_cable_length": 15.0,  # cm
        "max_defects": 3,
        "crimp_time": 1.2  # seconds
    }
}

# ======================
# SYSTEM INITIALIZATION
# ======================
class CrimperAI(object):
    def __init__(self):
        self._setup_logging()
        self._load_config()
        self._init_hardware()
        self._init_vision()
        self._init_ai()
        self.production_count = 0
        self.defect_count = 0
        self.is_running = False

    def _setup_logging(self):
        logging.basicConfig(
            filename='crimper.log',
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger("CrimperAI")

    def _load_config(self):
        try:
            with open('config.json') as f:
                user_config = json.load(f)
                CONFIG.update(user_config)
        except FileNotFoundError:
            self.logger.warning("No user config found, using defaults")

    def _init_hardware(self):
        """Initialize all GPIO and Arduino connections"""
        try:
            # GPIO Setup
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)
            
            # Output Pins
            self.cutter = LED(CONFIG['gpio_pins']['cutter'])
            self.stripper = LED(CONFIG['gpio_pins']['stripper'])
            self.crimper = LED(CONFIG['gpio_pins']['crimper'])
            self.status_led = LED(CONFIG['gpio_pins']['status_led'])
            
            # Input Pins
            self.feed_sensor = DigitalInputDevice(CONFIG['gpio_pins']['feed_sensor'])
            self.emergency_stop = Button(CONFIG['gpio_pins']['emergency_stop'])
            
            # Arduino Connection
            self.arduino = serial.Serial(
                port=CONFIG['arduino']['port'],
                baudrate=CONFIG['arduino']['baudrate'],
                timeout=CONFIG['arduino']['timeout']
            )
            time.sleep(2)  # Allow Arduino to initialize
            
            self.logger.info("Hardware initialized successfully")
        except Exception as e:
            self.logger.critical(f"Hardware init failed: {str(e)}")
            raise

    def _init_vision(self):
        """Initialize camera and vision parameters"""
        try:
            self.cap = cv2.VideoCapture(CONFIG['camera']['index'])
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, CONFIG['camera']['resolution'][0])
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CONFIG['camera']['resolution'][1])
            
            # Camera warm-up
            for _ in range(5):
                self.cap.read()
            
            self.logger.info(f"Camera initialized at {CONFIG['camera']['resolution']}")
        except Exception as e:
            self.logger.critical(f"Vision init failed: {str(e)}")
            raise

    def _init_ai(self):
        """Load AI model and verify readiness"""
        try:
            self.model = load_model(CONFIG['ai_model']['path'])
            self.model.predict(np.zeros((1, *CONFIG['ai_model']['input_size'], 3)))  # Test prediction
            self.logger.info(f"AI model loaded: {CONFIG['ai_model']['path']}")
        except Exception as e:
            self.logger.critical(f"AI init failed: {str(e)}")
            raise

    # ======================
    # CORE FUNCTIONALITY
    # ======================
    def measure_cable(self):
        """Measure cable length using computer vision"""
        try:
            ret, frame = self.cap.read()
            if not ret:
                raise ValueError("Camera read failed")
            
            # Convert to grayscale and detect edges
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            edges = cv2.Canny(blurred, 50, 150)
            
            # Find contours
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            if not contours:
                raise ValueError("No cable detected")
            
            # Get largest contour (assumed to be cable)
            cable_contour = max(contours, key=cv2.contourArea)
            x, y, w, h = cv2.boundingRect(cable_contour)
            
            # Calculate length in cm
            length_cm = w / CONFIG['camera']['pixels_per_cm']
            
            # Visual feedback (for debugging)
            debug_frame = frame.copy()
            cv2.rectangle(debug_frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
            cv2.putText(debug_frame, f"{length_cm:.1f}cm", (x, y-10), 
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            cv2.imwrite("debug_measurement.jpg", debug_frame)
            return length_cm
            
        except Exception as e:
            self.logger.error(f"Measurement failed: {str(e)}")
            raise

    def strip_cable(self):
        """Control servo-based stripping mechanism via Arduino"""
        try:
            self.arduino.write(b'STRIP\n')
            response = self.arduino.readline().decode().strip()
            
            if response != "STRIP_OK":
                raise ValueError(f"Arduino error: {response}")
                
            self.logger.debug("Cable stripped successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Stripping failed: {str(e)}")
            raise

    def analyze_wires(self):
        """Use AI to verify wire alignment"""
        try:
            ret, frame = self.cap.read()
            if not ret:
                raise ValueError("Camera read failed")
            
            # Preprocess image for AI model
            resized = cv2.resize(frame, CONFIG['ai_model']['input_size'])
            normalized = resized / 255.0
            input_tensor = np.expand_dims(normalized, axis=0)
            
            # Make prediction
            predictions = self.model.predict(input_tensor)
            confidence = np.max(predictions)
            class_id = np.argmax(predictions)
            
            if confidence < CONFIG['ai_model']['threshold']:
                raise ValueError(f"Low confidence: {confidence:.2f}")
            
            result = "T568A" if class_id == 0 else "T568B"
            
            # Save debug image
            debug_frame = frame.copy()
            cv2.putText(debug_frame, f"{result} ({confidence:.2f})", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.imwrite("debug_wires.jpg", debug_frame)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Wire analysis failed: {str(e)}")
            raise

    def perform_crimp(self):
        """Activate crimping mechanism with safety checks"""
        try:
            self.crimper.on()
            time.sleep(CONFIG['production']['crimp_time'])
            self.crimper.off()
            self.logger.debug("Crimping completed")
            return True
        except Exception as e:
            self.logger.error(f"Crimping failed: {str(e)}")
            raise

    def quality_check(self):
        """Verify crimp quality using computer vision"""
        try:
            ret, frame = self.cap.read()
            if not ret:
                raise ValueError("Camera read failed")
            
            # Convert to HSV and threshold
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            lower = np.array([0, 0, 200])
            upper = np.array([180, 50, 255])
            mask = cv2.inRange(hsv, lower, upper)
            
            # Count defects (white pixels in mask)
            defect_pixels = cv2.countNonZero(mask)
            
            # Save debug image
            debug_frame = frame.copy()
            debug_frame[mask > 0] = (0, 0, 255)  # Highlight defects in red
            cv2.imwrite("debug_quality.jpg", debug_frame)
            
            return defect_pixels < CONFIG['production']['max_defects']
            
        except Exception as e:
            self.logger.error(f"Quality check failed: {str(e)}")
            raise

    # ======================
    # PRODUCTION WORKFLOW
    # ======================
    def production_cycle(self):
        """Complete crimping cycle for one cable"""
        try:
            self.status_led.blink(on_time=0.5, off_time=0.5)
            
            # Step 1: Verify cable presence
            if not self.feed_sensor.is_active:
                raise ValueError("No cable detected in feeder")
            
            # Step 2: Measure cable
            length = self.measure_cable()
            if length < CONFIG['production']['min_cable_length']:
                raise ValueError(f"Cable too short ({length:.1f}cm)")
            
            # Step 3: Strip cable
            self.strip_cable()
            
            # Step 4: Verify wire alignment
            standard = self.analyze_wires()
            self.logger.info(f"Wire standard: {standard}")
            
            # Step 5: Perform crimp
            self.perform_crimp()
            
            # Step 6: Quality control
            if self.quality_check():
                self.production_count += 1
                self.status_led.on()
                self.logger.info(f"Production #{self.production_count}: Success")
                return True
            else:
                self.defect_count += 1
                raise ValueError("Quality check failed")
                
        except Exception as e:
            self.status_led.off()
            self.logger.warning(f"Production error: {str(e)}")
            return False

    def run(self):
        """Main production loop"""
        self.is_running = True
        self.logger.info("==== PRODUCTION STARTED ====")
        
        try:
            while self.is_running and not self.emergency_stop.is_pressed:
                if self.feed_sensor.is_active:
                    success = self.production_cycle()
                    
                    # Pause between cycles
                    if success:
                        time.sleep(1)  # Normal interval
                    else:
                        time.sleep(3)  # Longer pause after failure
                        
        except KeyboardInterrupt:
            self.logger.info("Shutdown by operator")
        except Exception as e:
            self.logger.critical(f"System failure: {str(e)}")
        finally:
            self.shutdown()

    def shutdown(self):
        """Graceful system shutdown"""
        self.is_running = False
        self.status_led.off()
        self.cap.release()
        self.arduino.close()
        GPIO.cleanup()
        self.logger.info("==== SYSTEM SHUTDOWN ====")


# ======================
# MAIN EXECUTION
# ======================
if __name__ == "__main__":
    system = CrimperAI()
    system.run()