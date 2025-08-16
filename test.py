from WireAlignment import check_wire_order

def test_single_image():
    result = check_wire_order("test_images/sample_t568a.jpg")  # Replace with your actual image
    print("Predicted Alignment:", result)

if __name__ == "__main__":
    test_single_image()
