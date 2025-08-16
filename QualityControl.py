def quality_check(image_path):
    img = cv2.imread(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY)
    contours, _ = cv2.findContours(thresh, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    
    defects = 0
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < 100:  # Small contours = potential defects
            defects += 1
    
    if defects > 2:
        print("Quality Check FAILED: Misaligned wires")
        return False
    else:
        print("Quality Check PASSED")
        return True
    