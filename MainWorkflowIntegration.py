from time import sleep

def automated_crimping_workflow():
    # Step 1: Feed & Measure Cable
    length = measure_cable_length()
    if length < 10:  # Minimum length check
        print("Cable too short. Rejecting.")
        return
    
    # Step 2: Strip Cable
    strip_cable()
    
    # Step 3: Align Wires (AI)
    alignment = check_wire_order("wire_ends.jpg")
    print(f"Wire Alignment: {alignment}")
    
    # Step 4: Crimp RJ45
    crimp_connector()
    
    # Step 5: Quality Check
    if quality_check("crimped_connector.jpg"):
        print("Cable Accepted")
    else:
        print("Cable Rejected")

automated_crimping_workflow()