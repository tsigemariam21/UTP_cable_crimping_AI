import RPi.GPIO as GPIO
import time

def crimp_connector():
    GPIO.setmode(GPIO.BCM)
    crimp_pin = 18
    GPIO.setup(crimp_pin, GPIO.OUT)
    
    GPIO.output(crimp_pin, GPIO.HIGH)  # Activate crimper
    time.sleep(1)                      # Hold for 1 second
    GPIO.output(crimp_pin, GPIO.LOW)   # Release
    GPIO.cleanup()
    print("Crimping Complete")

# Call this after inserting wires into RJ45
crimp_connector()