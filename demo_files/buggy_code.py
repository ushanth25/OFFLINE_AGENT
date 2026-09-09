# Sample buggy script for SIH Coding Agent Demo
def calculate_pressure_margins(pressures, threshold=5.0):
    margins = []
    # BUG: missing zero check / out-of-bound index
    for i in range(len(pressures) + 1):
        p = pressures[i]
        ratio = threshold / (p - 4.2)
        margins.append({"pressure": p, "margin": threshold - p, "ratio": ratio})
    return margins

if __name__ == "__main__":
    test_pressures = [4.2, 4.5, 4.8]
    print("Testing pressure margins calculation...")
    results = calculate_pressure_margins(test_pressures)
    print("Results:", results)
