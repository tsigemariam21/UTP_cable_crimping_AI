import cv2
import numpy as np

def measure_cable_length(camera_port=0):
    cap = cv2.VideoCapture(camera_port)
    while True:
        ret, frame = cap.read()
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if contours:
            cable_contour = max(contours, key=cv2.contourArea)
            x, y, w, h = cv2.boundingRect(cable_contour)
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
            length_pixels = w  # Assuming horizontal cable
            length_cm = (length_pixels / pixels_per_cm)  # Calibrate `pixels_per_cm`
            print(f"Cable Length: {length_cm:.2f} cm")
        
        cv2.imshow("Cable Measurement", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()
    return length_cm