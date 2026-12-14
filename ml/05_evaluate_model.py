# ============================================================
# CarbonShift
# Step 5: Model Evaluation
# ============================================================

import os
import sys

import pandas as pd
import joblib
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)


# ------------------------------------------------------------
# 1. PROJECT PATHS
# ------------------------------------------------------------

PROJECT_ROOT = r"E:\CarbonShift"

DATASET_FILE = os.path.join(
    PROJECT_ROOT,
    "results",
    "cleaned_carbonshift_dataset.csv"
)

MODEL_FILE = os.path.join(
    PROJECT_ROOT,
    "models",
    "carbon_model.pkl"
)

RESULTS_FOLDER = os.path.join(
    PROJECT_ROOT,
    "results"
)

PREDICTION_FILE = os.path.join(
    RESULTS_FOLDER,
    "prediction_results.csv"
)

SCATTER_FILE = os.path.join(
    RESULTS_FOLDER,
    "actual_vs_predicted_scatter.png"
)

LINE_FILE = os.path.join(
    RESULTS_FOLDER,
    "actual_vs_predicted.png"
)


# ------------------------------------------------------------
# 2. HEADER
# ------------------------------------------------------------

print("=" * 65)
print("              CARBONSHIFT MODEL EVALUATION")
print("=" * 65)


# ------------------------------------------------------------
# 3. CHECK FILES
# ------------------------------------------------------------

print("\nChecking required files...")

if not os.path.exists(DATASET_FILE):
    print("\nERROR: Dataset not found.")
    print(DATASET_FILE)
    print("\nRun Step 2 first.")
    sys.exit(1)

if not os.path.exists(MODEL_FILE):
    print("\nERROR: Model not found.")
    print(MODEL_FILE)
    print("\nRun Step 3 first.")
    sys.exit(1)

print("Dataset found.")
print("Model found.")


# ------------------------------------------------------------
# 4. LOAD DATASET
# ------------------------------------------------------------

print("\nLoading dataset...")

try:
    df = pd.read_csv(DATASET_FILE)
except Exception as error:
    print("\nERROR while loading dataset:")
    print(error)
    sys.exit(1)

print("Dataset loaded successfully.")
print("Rows:", len(df))


# ------------------------------------------------------------
# 5. FEATURES
# ------------------------------------------------------------

features = [
    "cpu_required_percent",
    "memory_required_percent",
    "storage_required_gb",
    "duration_minutes",
    "priority",
    "deadline_minutes",
    "power_watts",
    "carbon_intensity_gco2_kwh",
    "renewable_percentage",
    "pue"
]

target = "carbon_emission_gco2"


# ------------------------------------------------------------
# 6. CHECK COLUMNS
# ------------------------------------------------------------

missing_columns = [
    column
    for column in features + [target]
    if column not in df.columns
]

if missing_columns:

    print("\nERROR: Missing columns:")

    for column in missing_columns:
        print("-", column)

    sys.exit(1)


# ------------------------------------------------------------
# 7. REMOVE MISSING DATA
# ------------------------------------------------------------

df = df.dropna(
    subset=features + [target]
)

if len(df) < 10:
    print("\nERROR: Not enough data for evaluation.")
    sys.exit(1)


# ------------------------------------------------------------
# 8. PREPARE DATA
# ------------------------------------------------------------

X = df[features]
y = df[target]


# ------------------------------------------------------------
# 9. TRAIN / TEST SPLIT
# ------------------------------------------------------------

print("\nCreating test dataset...")

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42
)

print("Training samples:", len(X_train))
print("Testing samples :", len(X_test))


# ------------------------------------------------------------
# 10. LOAD MODEL
# ------------------------------------------------------------

print("\nLoading trained model...")

try:
    model = joblib.load(
        MODEL_FILE
    )
except Exception as error:
    print("\nERROR while loading model:")
    print(error)
    sys.exit(1)

print("Model loaded successfully.")


# ------------------------------------------------------------
# 11. PREDICTION
# ------------------------------------------------------------

print("\nGenerating predictions...")

try:
    y_pred = model.predict(X_test)
except Exception as error:
    print("\nERROR during prediction:")
    print(error)
    sys.exit(1)

print("Predictions generated successfully.")


# ------------------------------------------------------------
# 12. MODEL METRICS
# ------------------------------------------------------------

mae = mean_absolute_error(
    y_test,
    y_pred
)

mse = mean_squared_error(
    y_test,
    y_pred
)

rmse = mse ** 0.5

r2 = r2_score(
    y_test,
    y_pred
)


# ------------------------------------------------------------
# 13. DISPLAY METRICS
# ------------------------------------------------------------

print("\n")
print("=" * 65)
print("                  MODEL PERFORMANCE")
print("=" * 65)

print(f"\nMAE  : {mae:.4f}")
print(f"RMSE : {rmse:.4f}")
print(f"R²   : {r2:.4f}")

print("\n")


# ------------------------------------------------------------
# 14. CREATE PREDICTION DATAFRAME
# ------------------------------------------------------------

prediction_results = pd.DataFrame({
    "actual_carbon_gco2": y_test.values,
    "predicted_carbon_gco2": y_pred
})

prediction_results["error_gco2"] = (
    prediction_results["actual_carbon_gco2"]
    - prediction_results["predicted_carbon_gco2"]
)

prediction_results["absolute_error_gco2"] = (
    prediction_results["error_gco2"]
    .abs()
)


# ------------------------------------------------------------
# 15. SAVE PREDICTIONS
# ------------------------------------------------------------

prediction_results.to_csv(
    PREDICTION_FILE,
    index=False
)

print("Prediction results saved:")
print(PREDICTION_FILE)


# ------------------------------------------------------------
# 16. CREATE SCATTER PLOT
# ------------------------------------------------------------

print("\nCreating actual vs predicted scatter plot...")

plt.figure(
    figsize=(8, 6)
)

plt.scatter(
    y_test,
    y_pred,
    alpha=0.6
)

minimum = min(
    y_test.min(),
    y_pred.min()
)

maximum = max(
    y_test.max(),
    y_pred.max()
)

plt.plot(
    [minimum, maximum],
    [minimum, maximum],
    linestyle="--"
)

plt.xlabel(
    "Actual Carbon Emission (gCO₂)"
)

plt.ylabel(
    "Predicted Carbon Emission (gCO₂)"
)

plt.title(
    "Actual vs Predicted Carbon Emission"
)

plt.grid(
    True,
    alpha=0.3
)

plt.tight_layout()

plt.savefig(
    SCATTER_FILE,
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print("Scatter plot saved:")
print(SCATTER_FILE)


# ------------------------------------------------------------
# 17. CREATE LINE PLOT
# ------------------------------------------------------------

print("\nCreating comparison plot...")

plot_count = min(
    100,
    len(prediction_results)
)

plot_data = prediction_results.iloc[
    :plot_count
]

plt.figure(
    figsize=(10, 6)
)

plt.plot(
    range(plot_count),
    plot_data["actual_carbon_gco2"],
    label="Actual"
)

plt.plot(
    range(plot_count),
    plot_data["predicted_carbon_gco2"],
    label="Predicted"
)

plt.xlabel(
    "Test Sample"
)

plt.ylabel(
    "Carbon Emission (gCO₂)"
)

plt.title(
    "Actual vs Predicted Carbon Emission"
)

plt.legend()

plt.grid(
    True,
    alpha=0.3
)

plt.tight_layout()

plt.savefig(
    LINE_FILE,
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print("Comparison plot saved:")
print(LINE_FILE)


# ------------------------------------------------------------
# 18. FINAL SUMMARY
# ------------------------------------------------------------

print("\n")
print("=" * 65)
print("             STEP 5 COMPLETED SUCCESSFULLY")
print("=" * 65)

print("\nModel Evaluation Results")

print(
    f"\nMAE  : {mae:.4f}"
)

print(
    f"RMSE : {rmse:.4f}"
)

print(
    f"R²   : {r2:.4f}"
)

print("\nGenerated files:")

print(
    "\n1. Prediction results:"
)

print(
    PREDICTION_FILE
)

print(
    "\n2. Scatter graph:"
)

print(
    SCATTER_FILE
)

print(
    "\n3. Actual vs predicted graph:"
)

print(
    LINE_FILE
)

print("\nNext step:")

print(
    "python ml\\06_scheduler.py"
)

print("\n")
print("=" * 65)