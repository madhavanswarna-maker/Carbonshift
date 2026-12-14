# ============================================================
# CarbonShift
# Step 4: Carbon Emission Prediction
# ============================================================

import os
import sys
import pandas as pd
import joblib


# ------------------------------------------------------------
# 1. PROJECT PATHS
# ------------------------------------------------------------

PROJECT_ROOT = r"E:\CarbonShift"

MODEL_FILE = os.path.join(
    PROJECT_ROOT,
    "models",
    "carbon_model.pkl"
)


# ------------------------------------------------------------
# 2. HEADER
# ------------------------------------------------------------

print("=" * 65)
print("              CARBONSHIFT CARBON PREDICTION")
print("=" * 65)


# ------------------------------------------------------------
# 3. CHECK MODEL FILE
# ------------------------------------------------------------

print("\nChecking trained model...")

if not os.path.exists(MODEL_FILE):

    print("\nERROR: Trained model was not found.")

    print("\nExpected model:")
    print(MODEL_FILE)

    print("\nPlease run Step 3 first:")
    print("python ml\\03_train_model.py")

    sys.exit(1)


print("Model found:")
print(MODEL_FILE)


# ------------------------------------------------------------
# 4. LOAD MODEL
# ------------------------------------------------------------

print("\nLoading trained model...")

try:

    model = joblib.load(
        MODEL_FILE
    )

except Exception as error:

    print("\nERROR: Model could not be loaded.")
    print(error)

    sys.exit(1)


print("Model loaded successfully!")


# ------------------------------------------------------------
# 5. CREATE SAMPLE WORKLOAD
# ------------------------------------------------------------

print("\nCreating sample cloud workload...")

new_task = pd.DataFrame([
    {
        "cpu_required_percent": 60,
        "memory_required_percent": 50,
        "storage_required_gb": 20,
        "duration_minutes": 30,
        "priority": 2,
        "deadline_minutes": 60,
        "power_watts": 250,
        "carbon_intensity_gco2_kwh": 400,
        "renewable_percentage": 30,
        "pue": 1.3
    }
])


# ------------------------------------------------------------
# 6. DISPLAY INPUT
# ------------------------------------------------------------

print("\nWorkload Input")
print("-" * 65)

for column in new_task.columns:

    print(
        f"{column:<35}: {new_task[column].iloc[0]}"
    )


# ------------------------------------------------------------
# 7. PREDICT CARBON
# ------------------------------------------------------------

print("\nPredicting carbon emission...")

try:

    prediction = model.predict(
        new_task
    )

except Exception as error:

    print("\nERROR during prediction:")
    print(error)

    sys.exit(1)


# ------------------------------------------------------------
# 8. GET PREDICTION VALUE
# ------------------------------------------------------------

predicted_carbon = float(
    prediction[0]
)


# ------------------------------------------------------------
# 9. CALCULATE ENERGY
# ------------------------------------------------------------

power_kw = (
    new_task["power_watts"].iloc[0]
    / 1000
)

duration_hours = (
    new_task["duration_minutes"].iloc[0]
    / 60
)

it_energy = (
    power_kw
    * duration_hours
)

facility_energy = (
    it_energy
    * new_task["pue"].iloc[0]
)


# ------------------------------------------------------------
# 10. DISPLAY RESULT
# ------------------------------------------------------------

print("\n")
print("=" * 65)
print("                 PREDICTION RESULT")
print("=" * 65)

print(
    f"\nPredicted Carbon Emission : "
    f"{predicted_carbon:.2f} gCO₂"
)

print(
    f"IT Energy Consumption    : "
    f"{it_energy:.4f} kWh"
)

print(
    f"Facility Energy          : "
    f"{facility_energy:.4f} kWh"
)

print(
    f"Carbon Intensity         : "
    f"{new_task['carbon_intensity_gco2_kwh'].iloc[0]} gCO₂/kWh"
)

print(
    f"Renewable Energy        : "
    f"{new_task['renewable_percentage'].iloc[0]}%"
)

print(
    f"PUE                      : "
    f"{new_task['pue'].iloc[0]}"
)


# ------------------------------------------------------------
# 11. INTERPRETATION
# ------------------------------------------------------------

print("\n")
print("=" * 65)
print("                    INTERPRETATION")
print("=" * 65)

print(
    "\nThe Random Forest model estimated the carbon emission"
)

print(
    "for the given cloud workload using its resource and"
)

print(
    "environmental characteristics."
)


# ------------------------------------------------------------
# 12. FINAL MESSAGE
# ------------------------------------------------------------

print("\n")
print("=" * 65)
print("             STEP 4 COMPLETED SUCCESSFULLY")
print("=" * 65)

print("\nThe ML model is ready for CarbonShift.")

print("\nNext step:")
print("python ml\\05_evaluate_model.py")

print("\n")
print("=" * 65)