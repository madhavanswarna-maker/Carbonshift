import pandas as pd
import joblib
import numpy as np


# -------------------------------------------------
# Load ML model
# -------------------------------------------------

MODEL_PATH = r"E:\CarbonShift\models\carbon_model.pkl"

model = joblib.load(MODEL_PATH)


# -------------------------------------------------
# AWS Region Environmental Profiles
# -------------------------------------------------

REGION_PROFILES = {

    "us-east-1": {
        "carbon_intensity": 400,
        "renewable_percentage": 30,
        "pue": 1.30
    },

    "us-west-2": {
        "carbon_intensity": 250,
        "renewable_percentage": 55,
        "pue": 1.25
    },

    "eu-west-1": {
        "carbon_intensity": 220,
        "renewable_percentage": 60,
        "pue": 1.20
    },

    "ap-south-1": {
        "carbon_intensity": 300,
        "renewable_percentage": 45,
        "pue": 1.30
    },

    "ap-southeast-1": {
        "carbon_intensity": 350,
        "renewable_percentage": 40,
        "pue": 1.28
    }
}


# -------------------------------------------------
# AWS Cost Dataset
# -------------------------------------------------

COST_DATA_PATH = (
    r"E:\CarbonShift\dataset\additional"
    r"\04_aws_region_cost_reference.csv"
)


# -------------------------------------------------
# Intelligent Scheduler
# -------------------------------------------------

def schedule_workload(task):

    df = pd.read_csv(COST_DATA_PATH)

    candidates = []


    # -------------------------------------------------
    # Evaluate every AWS option
    # -------------------------------------------------

    for _, row in df.iterrows():

        region_code = str(row["region_code"])

        # Skip regions without environmental information
        if region_code not in REGION_PROFILES:
            continue

        profile = REGION_PROFILES[region_code]


        # -------------------------------------------------
        # Model input
        # -------------------------------------------------

        model_input = pd.DataFrame([{

            "cpu_required_percent":
                float(task["cpu_required_percent"]),

            "memory_required_percent":
                float(task["memory_required_percent"]),

            "storage_required_gb":
                float(task["storage_required_gb"]),

            "duration_minutes":
                float(task["duration_minutes"]),

            "priority":
                float(task["priority"]),

            "deadline_minutes":
                float(task["deadline_minutes"]),

            "power_watts":
                float(task["power_watts"]),

            "carbon_intensity_gco2_kwh":
                float(profile["carbon_intensity"]),

            "renewable_percentage":
                float(profile["renewable_percentage"]),

            "pue":
                float(profile["pue"])
        }])


        # -------------------------------------------------
        # Predict carbon
        # -------------------------------------------------

        predicted_carbon = model.predict(model_input)[0]

        predicted_carbon = float(predicted_carbon)


        # -------------------------------------------------
        # Calculate cost
        # -------------------------------------------------

        duration_hours = (
            float(task["duration_minutes"]) / 60
        )

        hourly_cost = float(
            row["on_demand_usd_per_hour"]
        )

        estimated_cost = (
            hourly_cost * duration_hours
        )


        # -------------------------------------------------
        # Deadline check
        # -------------------------------------------------

        deadline_feasible = (
            float(task["duration_minutes"])
            <= float(task["deadline_minutes"])
        )


        # -------------------------------------------------
        # Create candidate
        # -------------------------------------------------

        candidate = {

            "region_code":
                str(row["region_code"]),

            "region_name":
                str(row["region_name"]),

            "instance_type":
                str(row["instance_type"]),

            "predicted_carbon_gco2":
                float(predicted_carbon),

            "estimated_cost_usd":
                float(estimated_cost),

            "renewable_percentage":
                float(profile["renewable_percentage"]),

            "carbon_intensity":
                float(profile["carbon_intensity"]),

            "deadline_feasible":
                bool(deadline_feasible)
        }


        candidates.append(candidate)


    # -------------------------------------------------
    # Check candidates
    # -------------------------------------------------

    if not candidates:

        return {
            "status": "error",
            "message": "No suitable scheduling options found."
        }


    # -------------------------------------------------
    # Normalize carbon and cost
    # -------------------------------------------------

    carbon_values = [
        float(c["predicted_carbon_gco2"])
        for c in candidates
    ]

    cost_values = [
        float(c["estimated_cost_usd"])
        for c in candidates
    ]


    min_carbon = min(carbon_values)
    max_carbon = max(carbon_values)

    min_cost = min(cost_values)
    max_cost = max(cost_values)


    for candidate in candidates:

        if max_carbon == min_carbon:

            carbon_score = 0

        else:

            carbon_score = (
                (
                    candidate["predicted_carbon_gco2"]
                    - min_carbon
                )
                /
                (
                    max_carbon
                    - min_carbon
                )
            )


        if max_cost == min_cost:

            cost_score = 0

        else:

            cost_score = (
                (
                    candidate["estimated_cost_usd"]
                    - min_cost
                )
                /
                (
                    max_cost
                    - min_cost
                )
            )


        # -------------------------------------------------
        # Carbon + Cost weighted score
        # -------------------------------------------------

        candidate["score"] = float(
            (0.70 * carbon_score)
            +
            (0.30 * cost_score)
        )


    # -------------------------------------------------
    # Prefer deadline-feasible options
    # -------------------------------------------------

    feasible_candidates = [

        c for c in candidates

        if c["deadline_feasible"]
    ]


    if feasible_candidates:

        candidates = feasible_candidates


    # -------------------------------------------------
    # Sort by score
    # -------------------------------------------------

    candidates.sort(
        key=lambda x: float(x["score"])
    )


    # -------------------------------------------------
    # Best recommendation
    # -------------------------------------------------

    recommendation = candidates[0]


    # Remove score from recommendation if desired
    # But keeping it is useful for the dashboard.


    # -------------------------------------------------
    # Clean NumPy values
    # -------------------------------------------------

    for candidate in candidates:

        for key, value in candidate.items():

            if isinstance(value, np.integer):

                candidate[key] = int(value)

            elif isinstance(value, np.floating):

                candidate[key] = float(value)

            elif isinstance(value, np.bool_):

                candidate[key] = bool(value)


    # -------------------------------------------------
    # Final response
    # -------------------------------------------------

    return {

        "status": "success",

        "recommendation": recommendation,

        "comparison": candidates[:10]
    }