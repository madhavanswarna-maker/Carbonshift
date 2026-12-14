# ============================================================
# CarbonShift
# Step 3: Train Machine Learning Model
# Model: Random Forest Regressor
# Target: carbon_emission_gco2
# ============================================================

import os
import sys
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


# ------------------------------------------------------------
# 1. PROJECT PATHS
# ------------------------------------------------------------

PROJECT_ROOT = r"E:\CarbonShift"

INPUT_FILE = os.path.join(
    PROJECT_ROOT,
    "results",
    "cleaned_carbonshift_dataset.csv"
)

MODEL_FOLDER = os.path.join(
    PROJECT_ROOT,
    "models"
)

MODEL_FILE = os.path.join(
    MODEL_FOLDER,
    "carbon_model.pkl"
)


# ------------------------------------------------------------
# 2. CHECK INPUT FILE
# ------------------------------------------------------------

print("=" * 65)
print("              CARBONSHIFT ML MODEL TRAINING")
print("=" * 65)

print("\nChecking dataset...")

if not os.path.exists(INPUT_FILE):
    print("\nERROR: Cleaned dataset was not found.")
    print("Expected file:")
    print(INPUT_FILE)

    print("\nPlease run Step 2 first:")
    print("python ml\\02_preprocess.py")

    sys.exit(1)

print("Dataset found:")
print(INPUT_FILE)


# ------------------------------------------------------------
# 3. CREATE MODEL DIRECTORY
# ------------------------------------------------------------

os.makedirs(MODEL_FOLDER, exist_ok=True)


# ------------------------------------------------------------
# 4. LOAD DATASET
# ------------------------------------------------------------

print("\nLoading dataset...")

try:
    df = pd.read_csv(INPUT_FILE)
except Exception as error:
    print("\nERROR while loading dataset:")
    print(error)
    sys.exit(1)


print("Dataset loaded successfully.")

print("\nDataset shape:")
print("Rows    :", df.shape[0])
print("Columns :", df.shape[1])


# ------------------------------------------------------------
# 5. DEFINE FEATURES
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
# 6. CHECK REQUIRED COLUMNS
# ------------------------------------------------------------

print("\nChecking required columns...")

missing_columns = [
    column
    for column in features + [target]
    if column not in df.columns
]

if missing_columns:
    print("\nERROR: The following columns are missing:")

    for column in missing_columns:
        print("-", column)

    print("\nAvailable columns:")
    print(df.columns.tolist())

    sys.exit(1)

print("All required columns are available.")


# ------------------------------------------------------------
# 7. REMOVE MISSING VALUES
# ------------------------------------------------------------

print("\nChecking missing values...")

before_rows = len(df)

df = df.dropna(
    subset=features + [target]
)

after_rows = len(df)

print("Rows before cleaning :", before_rows)
print("Rows after cleaning  :", after_rows)

if len(df) < 10:
    print("\nERROR: Not enough data available for training.")
    sys.exit(1)


# ------------------------------------------------------------
# 8. PREPARE X AND Y
# ------------------------------------------------------------

X = df[features]
y = df[target]


print("\nFeatures used for training:")

for feature in features:
    print("-", feature)

print("\nTarget:")
print("-", target)


# ------------------------------------------------------------
# 9. TRAIN / TEST SPLIT
# ------------------------------------------------------------

print("\nSplitting dataset...")

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42
)

print("Training samples :", len(X_train))
print("Testing samples  :", len(X_test))


# ------------------------------------------------------------
# 10. CREATE RANDOM FOREST MODEL
# ------------------------------------------------------------

print("\nCreating Random Forest model...")

model = RandomForestRegressor(
    n_estimators=100,
    random_state=42,
    n_jobs=-1
)


# ------------------------------------------------------------
# 11. TRAIN MODEL
# ------------------------------------------------------------

print("Training model...")
print("Please wait...")

try:
    model.fit(
        X_train,
        y_train
    )
except Exception as error:
    print("\nERROR during model training:")
    print(error)
    sys.exit(1)

print("Model training completed successfully!")


# ------------------------------------------------------------
# 12. MAKE PREDICTIONS
# ------------------------------------------------------------

print("\nGenerating predictions...")

try:
    y_pred = model.predict(X_test)
except Exception as error:
    print("\nERROR during prediction:")
    print(error)
    sys.exit(1)


# ------------------------------------------------------------
# 13. CALCULATE MODEL PERFORMANCE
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
# 14. DISPLAY RESULTS
# ------------------------------------------------------------

print("\n")
print("=" * 65)
print("                 MODEL PERFORMANCE")
print("=" * 65)

print(f"MAE  : {mae:.4f}")
print(f"RMSE : {rmse:.4f}")
print(f"R²   : {r2:.4f}")

print("=" * 65)


# ------------------------------------------------------------
# 15. FEATURE IMPORTANCE
# ------------------------------------------------------------

print("\nFeature Importance")
print("-" * 65)

feature_importance = pd.DataFrame({
    "feature": features,
    "importance": model.feature_importances_
})

feature_importance = feature_importance.sort_values(
    by="importance",
    ascending=False
)

print(
    feature_importance.to_string(
        index=False
    )
)


# ------------------------------------------------------------
# 16. SAVE FEATURE IMPORTANCE
# ------------------------------------------------------------

importance_file = os.path.join(
    PROJECT_ROOT,
    "results",
    "feature_importance.csv"
)

feature_importance.to_csv(
    importance_file,
    index=False
)

print("\nFeature importance saved to:")
print(importance_file)


# ------------------------------------------------------------
# 17. SAVE MODEL
# ------------------------------------------------------------

print("\nSaving trained model...")

try:
    joblib.dump(
        model,
        MODEL_FILE
    )
except Exception as error:
    print("\nERROR while saving model:")
    print(error)
    sys.exit(1)

print("Model saved successfully!")


# ------------------------------------------------------------
# 18. VERIFY MODEL FILE
# ------------------------------------------------------------

if os.path.exists(MODEL_FILE):

    file_size = os.path.getsize(
        MODEL_FILE
    )

    print("\nModel verification successful.")

    print("Model file:")
    print(MODEL_FILE)

    print(
        "Model size:",
        round(file_size / 1024, 2),
        "KB"
    )

else:

    print("\nERROR: Model file was not created.")
    sys.exit(1)


# ------------------------------------------------------------
# 19. FINAL SUMMARY
# ------------------------------------------------------------

print("\n")
print("=" * 65)
print("              STEP 3 COMPLETED SUCCESSFULLY")
print("=" * 65)

print("\nModel type:")
print("Random Forest Regressor")

print("\nTarget:")
print("carbon_emission_gco2")

print("\nTraining samples:")
print(len(X_train))

print("\nTesting samples:")
print(len(X_test))

print("\nMAE:")
print(round(mae, 4))

print("\nRMSE:")
print(round(rmse, 4))

print("\nR²:")
print(round(r2, 4))

print("\nModel saved at:")
print(MODEL_FILE)

print("\nFeature importance saved at:")
print(importance_file)

print("\nNext step:")
print("python ml\\04_predict.py")

print("\n")
print("=" * 65)