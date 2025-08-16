import tensorflow as tf
import cv2
import numpy as np

# Load pre-trained model (train with labeled images of T568A/B wires)
model = tf.keras.models.load_model('wire_alignment_model.h5')

def check_wire_order(image_path):
    img = cv2.imread(image_path)
    img = cv2.resize(img, (224, 224))  # Resize for model input
    img = img / 255.0  # Normalize
    prediction = model.predict(np.expand_dims(img, axis=0))
    return "T568A" if prediction[0][0] > 0.5 else "T568B"

# Example usage:
alignment = check_wire_order("cable_wires.jpg")
print(f"Wire Standard: {alignment}")