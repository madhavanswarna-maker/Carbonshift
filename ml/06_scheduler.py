# ============================================================
# CarbonShift
# Step 6: Intelligent Workload Scheduler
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

AWS_FILE = os.path.join(
    PROJECT_ROOT,
    "dataset",
    "additional",
    "04_aws_region_cost_reference.csv"
)


# ------------------------------------------------------------
# 2. HEADER
# ------------------------------------------------------------

print("=" * 70)
print("             CARBONSHIFT INTELLIGENT SCHEDULER")
print("=" * 70)


# ------------------------------------------------------------
# 3. CHECK MODEL
# ------------------------------------------------------------

print("\nChecking ML model...")

if not os.path.exists(MODEL_FILE):

    print("\nERROR: ML model not found.")
    print(MODEL_FILE)

    print("\nRun:")
    print("python ml\\03_train_model.py")

    sys.exit(1)

print("ML model found.")


# ------------------------------------------------------------
# 4. LOAD MODEL
# ------------------------------------------------------------

print("\nLoading ML model...")

try:

    model = joblib.load(
        MODEL_FILE
    )

except Exception as error:

    print("\nERROR while loading model:")
    print(error)

    sys.exit(1)

print("ML model loaded successfully.")


# ------------------------------------------------------------
# 5. LOAD AWS REGION DATA
# ------------------------------------------------------------

print("\nLoading data center cost data...")

if not os.path.exists(AWS_FILE):

    print("\nERROR: AWS region dataset not found.")
    print(AWS_FILE)

    sys.exit(1)

try:

    aws_df = pd.read_csv(
        AWS_FILE
    )

except Exception as error:

    print("\nERROR while loading AWS dataset:")
    print(error)

    sys.exit(1)


print("AWS region dataset loaded.")
print("Rows:", len(aws_df))


# ------------------------------------------------------------
# 6. DISPLAY COLUMNS
# ------------------------------------------------------------

print("\nAvailable AWS dataset columns:")

print(
    aws_df.columns.tolist()
)


# ------------------------------------------------------------
# 7. FIND COST COLUMN
# ------------------------------------------------------------

possible_cost_columns = [
    "on_demand_usd_per_hour",
    "hourly_cost",
    "hourly_cost_usd",
    "cost",
    "price",
    "price_usd"
]

cost_column = None

for column in possible_cost_columns:

    if column in aws_df.columns:

        cost_column = column
        break


if cost_column is None:

    print(
        "\nWARNING: Cost column not found."
    )

    print(
        "Using default project cost values."
    )

    aws_df["project_cost"] = [
        0.12,
        0.10,
        0.08
    ][:len(aws_df)]

    cost_column = "project_cost"


# ------------------------------------------------------------
# 8. FIND REGION COLUMN
# ------------------------------------------------------------

possible_region_columns = [
    "region_code",
    "region",
    "Region",
    "aws_region"
]

region_column = None

for column in possible_region_columns:

    if column in aws_df.columns:

        region_column = column
        break


if region_column is None:

    aws_df["project_region"] = [
        "REGION-A",
        "REGION-B",
        "REGION-C"
    ][:len(aws_df)]

    region_column = "project_region"


# ------------------------------------------------------------
# 9. FIND REGION NAME
# ------------------------------------------------------------

possible_name_columns = [
    "region_name",
    "name",
    "Region Name",
    "location"
]

name_column = None

for column in possible_name_columns:

    if column in aws_df.columns:

        name_column = column
        break


if name_column is None:

    aws_df["project_name"] = [
        "Green Data Center",
        "Balanced Data Center",
        "Cost Efficient Data Center"
    ][:len(aws_df)]

    name_column = "project_name"


# ------------------------------------------------------------
# 10. SAMPLE WORKLOAD
# ------------------------------------------------------------

task = {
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


print("\n")
print("=" * 70)
print("                    WORKLOAD")
print("=" * 70)

for key, value in task.items():

    print(
        f"{key:<35}: {value}"
    )


# ------------------------------------------------------------
# 11. ENVIRONMENTAL DATA
# ------------------------------------------------------------

environmental_data = [
    {
        "carbon_intensity": 250,
        "renewable_percentage": 70,
        "pue": 1.15,
        "power_watts": 220
    },
    {
        "carbon_intensity": 400,
        "renewable_percentage": 30,
        "pue": 1.30,
        "power_watts": 250
    },
    {
        "carbon_intensity": 550,
        "renewable_percentage": 15,
        "pue": 1.40,
        "power_watts": 280
    }
]


# ------------------------------------------------------------
# 12. EVALUATE CANDIDATE DATA CENTERS
# ------------------------------------------------------------

results = []

print("\n")
print("=" * 70)
print("              EVALUATING DATA CENTERS")
print("=" * 70)


for index, row in aws_df.iterrows():

    environment = environmental_data[
        index % len(environmental_data)
    ]

    candidate = pd.DataFrame([
        {
            "cpu_required_percent":
                task["cpu_required_percent"],

            "memory_required_percent":
                task["memory_required_percent"],

            "storage_required_gb":
                task["storage_required_gb"],

            "duration_minutes":
                task["duration_minutes"],

            "priority":
                task["priority"],

            "deadline_minutes":
                task["deadline_minutes"],

            "power_watts":
                environment["power_watts"],

            "carbon_intensity_gco2_kwh":
                environment["carbon_intensity"],

            "renewable_percentage":
                environment["renewable_percentage"],

            "pue":
                environment["pue"]
        }
    ])


    # --------------------------------------------------------
    # PREDICT CARBON
    # --------------------------------------------------------

    predicted_carbon = float(
        model.predict(candidate)[0]
    )


    # --------------------------------------------------------
    # COST
    # --------------------------------------------------------

    hourly_cost = float(
        row[cost_column]
    )

    duration_hours = (
        task["duration_minutes"]
        / 60
    )

    estimated_cost = (
        hourly_cost
        * duration_hours
    )


    # --------------------------------------------------------
    # DEADLINE
    # --------------------------------------------------------

    deadline_feasible = (
        task["duration_minutes"]
        <= task["deadline_minutes"]
    )


    # --------------------------------------------------------
    # STORE RESULT
    # --------------------------------------------------------

    results.append(
        {
            "region_code":
                str(row[region_column]),

            "region_name":
                str(row[name_column]),

            "predicted_carbon_gco2":
                predicted_carbon,

            "estimated_cost_usd":
                estimated_cost,

            "carbon_intensity":
                environment["carbon_intensity"],

            "renewable_percentage":
                environment["renewable_percentage"],

            "pue":
                environment["pue"],

            "deadline_feasible":
                deadline_feasible
        }
    )


# ------------------------------------------------------------
# 13. DISPLAY CANDIDATES
# ------------------------------------------------------------

for item in results:

    print("\nRegion:", item["region_code"])

    print(
        "Data Center:",
        item["region_name"]
    )

    print(
        "Predicted Carbon:",
        round(
            item["predicted_carbon_gco2"],
            2
        ),
        "gCO₂"
    )

    print(
        "Estimated Cost: $",
        round(
            item["estimated_cost_usd"],
            4
        )
    )

    print(
        "Renewable:",
        item["renewable_percentage"],
        "%"
    )

    print(
        "Carbon Intensity:",
        item["carbon_intensity"],
        "gCO₂/kWh"
    )

    print(
        "Deadline:",
        "Feasible"
        if item["deadline_feasible"]
        else "Not Feasible"
    )


# ------------------------------------------------------------
# 14. NORMALIZE CARBON
# ------------------------------------------------------------

carbon_values = [
    item["predicted_carbon_gco2"]
    for item in results
]

cost_values = [
    item["estimated_cost_usd"]
    for item in results
]


min_carbon = min(
    carbon_values
)

max_carbon = max(
    carbon_values
)

min_cost = min(
    cost_values
)

max_cost = max(
    cost_values
)


# ------------------------------------------------------------
# 15. CALCULATE SCHEDULING SCORE
# ------------------------------------------------------------

for item in results:

    if max_carbon == min_carbon:

        carbon_score = 0

    else:

        carbon_score = (
            item["predicted_carbon_gco2"]
            - min_carbon
        ) / (
            max_carbon
            - min_carbon
        )


    if max_cost == min_cost:

        cost_score = 0

    else:

        cost_score = (
            item["estimated_cost_usd"]
            - min_cost
        ) / (
            max_cost
            - min_cost
        )


    # --------------------------------------------------------
    # CARBON + COST WEIGHTS
    # --------------------------------------------------------

    carbon_weight = 0.70
    cost_weight = 0.30


    final_score = (
        carbon_weight
        * carbon_score
        +
        cost_weight
        * cost_score
    )


    item["carbon_score"] = carbon_score
    item["cost_score"] = cost_score
    item["final_score"] = final_score


# ------------------------------------------------------------
# 16. FIND BEST SCHEDULE
# ------------------------------------------------------------

feasible_results = [
    item
    for item in results
    if item["deadline_feasible"]
]


if feasible_results:

    best = min(
        feasible_results,
        key=lambda x: x["final_score"]
    )

else:

    best = min(
        results,
        key=lambda x: x["final_score"]
    )


# ------------------------------------------------------------
# 17. DISPLAY FINAL RECOMMENDATION
# ------------------------------------------------------------

print("\n")
print("=" * 70)
print("                 BEST SCHEDULE")
print("=" * 70)

print(
    "\nRecommended Region:",
    best["region_code"]
)

print(
    "Data Center:",
    best["region_name"]
)

print(
    "Predicted Carbon:",
    round(
        best["predicted_carbon_gco2"],
        2
    ),
    "gCO₂"
)

print(
    "Estimated Cost: $",
    round(
        best["estimated_cost_usd"],
        4
    )
)

print(
    "Renewable Energy:",
    best["renewable_percentage"],
    "%"
)

print(
    "Carbon Intensity:",
    best["carbon_intensity"],
    "gCO₂/kWh"
)

print(
    "PUE:",
    best["pue"]
)

print(
    "Deadline:",
    "Feasible"
    if best["deadline_feasible"]
    else "Not Feasible"
)

print(
    "Final Scheduling Score:",
    round(
        best["final_score"],
        4
    )
)


# ------------------------------------------------------------
# 18. SAVE RESULTS
# ------------------------------------------------------------

scheduler_file = os.path.join(
    PROJECT_ROOT,
    "results",
    "scheduler_results.csv"
)

results_df = pd.DataFrame(
    results
)

results_df.to_csv(
    scheduler_file,
    index=False
)


# ------------------------------------------------------------
# 19. FINAL MESSAGE
# ------------------------------------------------------------

print("\n")
print("=" * 70)
print("           STEP 6 COMPLETED SUCCESSFULLY")
print("=" * 70)

print("\nScheduler results saved to:")

print(
    scheduler_file
)

print("\nCarbon weight :", carbon_weight)
print("Cost weight   :", cost_weight)

print("\nCarbonShift can now select a data center")
print("using carbon emission + cost + deadline.")

print("\nNext step:")
print("Connect the scheduler to the FastAPI backend.")

print("\n")
print("=" * 70)