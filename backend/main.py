from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from pydantic import BaseModel, Field

from pathlib import Path
from datetime import datetime, timedelta
import json
import math
import os
import shutil
import tempfile

import numpy as np
import pandas as pd
import joblib

from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split


# ============================================================
# CARBONSHIFT BACKEND
# ============================================================

app = FastAPI(
    title="CarbonShift API",
    version="2.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ============================================================
# PATHS
# ============================================================

BASE_PATH = Path(r"E:\CarbonShift")

MODEL_PATH = BASE_PATH / "models" / "carbon_model.pkl"

MAIN_DATASET = (
    BASE_PATH
    / "dataset"
    / "carbonshift"
    / "03_carbonshift_final_dataset.csv"
)

DATACENTER_DATASET = (
    BASE_PATH
    / "dataset"
    / "carbonshift"
    / "04_datacenter_reference.csv"
)

AWS_COST_DATASET = (
    BASE_PATH
    / "dataset"
    / "additional"
    / "04_aws_region_cost_reference.csv"
)

RESULTS_PATH = BASE_PATH / "results"

UPLOAD_DIR = RESULTS_PATH / "uploads"

SETTINGS_PATH = RESULTS_PATH / "settings.json"

HISTORY_PATH = RESULTS_PATH / "live_history.json"

FRONTEND_PATH = BASE_PATH / "frontend"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_PATH.mkdir(parents=True, exist_ok=True)


# ============================================================
# ML MODEL
# ============================================================

model = None

if MODEL_PATH.exists():
    try:
        model = joblib.load(MODEL_PATH)
        print("ML model loaded successfully.")
    except Exception as exc:
        print("WARNING: ML model could not be loaded:", exc)
else:
    print("WARNING: ML model file not found.")


FEATURES = [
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

TARGET = "carbon_emission_gco2"


# ============================================================
# CONSISTENT AWS REGION ENVIRONMENT PROFILES
# ============================================================

REGION_PROFILES = {
    "us-east-1": {
        "region_name": "US East (N. Virginia)",
        "data_center": "US East Data Center",
        "carbon_intensity": 250,
        "renewable_percentage": 70,
        "pue": 1.15
    },

    "us-west-2": {
        "region_name": "US West (Oregon)",
        "data_center": "US West Data Center",
        "carbon_intensity": 180,
        "renewable_percentage": 85,
        "pue": 1.12
    },

    "eu-west-1": {
        "region_name": "Europe (Ireland)",
        "data_center": "Europe Data Center",
        "carbon_intensity": 220,
        "renewable_percentage": 80,
        "pue": 1.18
    },

    "ap-south-1": {
        "region_name": "Asia Pacific (Mumbai)",
        "data_center": "Mumbai Data Center",
        "carbon_intensity": 550,
        "renewable_percentage": 25,
        "pue": 1.30
    },

    "ap-southeast-1": {
        "region_name": "Asia Pacific (Singapore)",
        "data_center": "Singapore Data Center",
        "carbon_intensity": 420,
        "renewable_percentage": 35,
        "pue": 1.25
    }
}


# ============================================================
# INSTANCE POWER PROFILES
# ============================================================

INSTANCE_POWER = {
    "t3.micro": 90,
    "t3.small": 120,
    "t3.medium": 170,
    "m5.large": 230
}


# ============================================================
# SETTINGS
# ============================================================

DEFAULT_SETTINGS = {
    "carbon_aware_scheduling": True,
    "cost_optimization": True,
    "deadline_checking": True,
    "carbon_weight": 0.70,
    "cost_weight": 0.30
}


def load_settings():
    if not SETTINGS_PATH.exists():
        return DEFAULT_SETTINGS.copy()

    try:
        with open(SETTINGS_PATH, "r", encoding="utf-8") as file:
            data = json.load(file)

        settings = DEFAULT_SETTINGS.copy()
        settings.update(data)

        return settings

    except Exception:
        return DEFAULT_SETTINGS.copy()


def save_settings(settings):
    with open(
        SETTINGS_PATH,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            settings,
            file,
            indent=4
        )


SETTINGS = load_settings()


# ============================================================
# REQUEST MODELS
# ============================================================

class TaskRequest(BaseModel):

    cpu_required_percent: float = Field(
        ge=0,
        le=100
    )

    memory_required_percent: float = Field(
        ge=0,
        le=100
    )

    storage_required_gb: float = Field(
        ge=0
    )

    duration_minutes: float = Field(
        gt=0
    )

    priority: float = Field(
        ge=1
    )

    deadline_minutes: float = Field(
        gt=0
    )

    power_watts: float = Field(
        gt=0
    )

    carbon_intensity_gco2_kwh: float = Field(
        ge=0
    )

    renewable_percentage: float = Field(
        ge=0,
        le=100
    )

    pue: float = Field(
        ge=1
    )


class SettingsRequest(BaseModel):

    carbon_aware_scheduling: bool = True

    cost_optimization: bool = True

    deadline_checking: bool = True

    carbon_weight: float = Field(
        default=0.70,
        ge=0,
        le=1
    )

    cost_weight: float = Field(
        default=0.30,
        ge=0,
        le=1
    )


# ============================================================
# HELPERS
# ============================================================

def read_csv(path: Path):

    if not path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Dataset not found: {path}"
        )

    try:
        return pd.read_csv(path)

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not read CSV: {exc}"
        )


def clean_number(value):

    try:
        value = float(value)

        if math.isnan(value):
            return None

        return round(value, 6)

    except Exception:
        return None


def find_column(columns, keywords):

    lowered = {
        str(column).lower(): column
        for column in columns
    }

    for key in keywords:

        for lower_name, original in lowered.items():

            if key in lower_name:
                return original

    return None


def percentile_75(series):

    values = pd.to_numeric(
        series,
        errors="coerce"
    ).dropna()

    if len(values) == 0:
        return None

    return float(
        np.percentile(values, 75)
    )


# ============================================================
# ROOT
# ============================================================

@app.get("/api")
def api_home():

    return {
        "message": "CarbonShift Backend is Running",
        "status": "online",
        "version": "2.0"
    }


# ============================================================
# HEALTH
# ============================================================

@app.get("/health")
def health():

    return {
        "status": "healthy",
        "model_loaded": model is not None
    }


# ============================================================
# CARBON PREDICTION
# ============================================================

@app.post("/predict-carbon")
def predict_carbon(task: TaskRequest):

    if model is None:

        raise HTTPException(
            status_code=503,
            detail="ML model is not available."
        )

    data = pd.DataFrame(
        [task.model_dump()]
    )[FEATURES]

    try:

        prediction = model.predict(data)[0]

        return {
            "predicted_carbon_gco2":
                round(float(prediction), 2),

            "duration_minutes":
                task.duration_minutes,

            "deadline_feasible":
                task.duration_minutes
                <= task.deadline_minutes
        }

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=f"Prediction error: {exc}"
        )


# ============================================================
# SCHEDULER
# ============================================================

@app.post("/schedule-task")
def schedule_task(task: TaskRequest):

    if model is None:

        raise HTTPException(
            status_code=503,
            detail="ML model is not available."
        )

    try:

        aws = read_csv(AWS_COST_DATASET)

        candidates = []

        duration_hours = (
            task.duration_minutes / 60
        )

        for _, row in aws.iterrows():

            region_code = str(
                row.get("region_code", "")
            )

            instance_type = str(
                row.get("instance_type", "")
            )

            if region_code not in REGION_PROFILES:
                continue

            profile = REGION_PROFILES[
                region_code
            ]

            hourly_cost = float(
                row.get(
                    "on_demand_usd_per_hour",
                    0
                )
            )

            power = INSTANCE_POWER.get(
                instance_type,
                180
            )

            energy_kwh = (
                power
                * duration_hours
                / 1000
                * profile["pue"]
            )

            carbon = (
                energy_kwh
                * profile["carbon_intensity"]
            )

            cost = (
                hourly_cost
                * duration_hours
            )

            deadline_feasible = (
                task.duration_minutes
                <= task.deadline_minutes
            )

            candidates.append({

                "region_code":
                    region_code,

                "region_name":
                    profile["region_name"],

                "data_center":
                    profile["data_center"],

                "instance_type":
                    instance_type,

                "predicted_carbon_gco2":
                    round(carbon, 2),

                "estimated_cost_usd":
                    round(cost, 4),

                "renewable_percentage":
                    profile[
                        "renewable_percentage"
                    ],

                "carbon_intensity":
                    profile[
                        "carbon_intensity"
                    ],

                "pue":
                    profile["pue"],

                "deadline_feasible":
                    deadline_feasible
            })

        if not candidates:

            raise HTTPException(
                status_code=404,
                detail="No AWS scheduling candidates found."
            )

        feasible = [
            item for item in candidates
            if item["deadline_feasible"]
        ]

        if (
            SETTINGS[
                "deadline_checking"
            ]
            and feasible
        ):
            candidates_for_score = feasible

        else:
            candidates_for_score = candidates

        carbon_values = [
            item["predicted_carbon_gco2"]
            for item in candidates_for_score
        ]

        cost_values = [
            item["estimated_cost_usd"]
            for item in candidates_for_score
        ]

        min_carbon = min(carbon_values)
        max_carbon = max(carbon_values)

        min_cost = min(cost_values)
        max_cost = max(cost_values)

        carbon_range = (
            max_carbon - min_carbon
        ) or 1

        cost_range = (
            max_cost - min_cost
        ) or 1

        for item in candidates_for_score:

            carbon_score = (
                item["predicted_carbon_gco2"]
                - min_carbon
            ) / carbon_range

            cost_score = (
                item["estimated_cost_usd"]
                - min_cost
            ) / cost_range

            if SETTINGS[
                "carbon_aware_scheduling"
            ]:

                carbon_weight = SETTINGS[
                    "carbon_weight"
                ]

            else:

                carbon_weight = 0

            if SETTINGS[
                "cost_optimization"
            ]:

                cost_weight = SETTINGS[
                    "cost_weight"
                ]

            else:

                cost_weight = 0

            total_weight = (
                carbon_weight
                + cost_weight
            ) or 1

            carbon_weight /= total_weight
            cost_weight /= total_weight

            final_score = (
                carbon_weight
                * carbon_score
                +
                cost_weight
                * cost_score
            )

            item["carbon_score"] = round(
                carbon_score,
                4
            )

            item["cost_score"] = round(
                cost_score,
                4
            )

            item["final_score"] = round(
                final_score,
                4
            )

        candidates_for_score.sort(
            key=lambda item:
            item["final_score"]
        )

        recommendation = (
            candidates_for_score[0]
        )

        carbon_saved = max(
            0,
            max_carbon
            - recommendation[
                "predicted_carbon_gco2"
            ]
        )

        reasons = []

        reasons.append(
            "Selected because it has the lowest combined scheduling score."
        )

        if recommendation[
            "predicted_carbon_gco2"
        ] == min_carbon:

            reasons.append(
                "It has the lowest predicted carbon among the feasible options."
            )

        if recommendation[
            "estimated_cost_usd"
        ] == min_cost:

            reasons.append(
                "It has the lowest estimated execution cost."
            )

        if recommendation[
            "renewable_percentage"
        ] >= 70:

            reasons.append(
                "Its region has a high renewable-energy percentage."
            )

        if recommendation[
            "deadline_feasible"
        ]:

            reasons.append(
                "The workload duration satisfies the deadline."
            )

        recommendation[
            "why_this_schedule"
        ] = reasons

        recommendation[
            "potential_carbon_difference_gco2"
        ] = round(
            carbon_saved,
            2
        )

        return {

            "recommendation":
                recommendation,

            "candidates":
                candidates_for_score,

            "weights": {
                "carbon_weight":
                    SETTINGS[
                        "carbon_weight"
                    ],

                "cost_weight":
                    SETTINGS[
                        "cost_weight"
                    ]
            }
        }

    except HTTPException:
        raise

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=f"Scheduler error: {exc}"
        )


# ============================================================
# ANALYTICS
# ============================================================

@app.get("/analytics")
def analytics():

    df = read_csv(MAIN_DATASET)

    carbon_col = find_column(
        df.columns,
        [
            "carbon_emission",
            "carbon"
        ]
    )

    energy_col = find_column(
        df.columns,
        [
            "energy_kwh",
            "energy"
        ]
    )

    renewable_col = find_column(
        df.columns,
        [
            "renewable_percentage",
            "renewable"
        ]
    )

    region_col = find_column(
        df.columns,
        [
            "region"
        ]
    )

    timestamp_col = find_column(
        df.columns,
        [
            "timestamp",
            "date"
        ]
    )

    carbon = pd.to_numeric(
        df[carbon_col],
        errors="coerce"
    )

    energy = pd.to_numeric(
        df[energy_col],
        errors="coerce"
    )

    renewable = pd.to_numeric(
        df[renewable_col],
        errors="coerce"
    )

    threshold = percentile_75(
        carbon
    )

    high_count = 0

    if threshold is not None:

        high_count = int(
            (
                carbon > threshold
            ).sum()
        )

    # -------------------------
    # Carbon trend
    # -------------------------

    carbon_trend = []

    if timestamp_col:

        temp = df.copy()

        temp[
            timestamp_col
        ] = pd.to_datetime(
            temp[timestamp_col],
            errors="coerce"
        )

        temp = temp.dropna(
            subset=[timestamp_col]
        )

        temp[
            "carbon_numeric"
        ] = pd.to_numeric(
            temp[carbon_col],
            errors="coerce"
        )

        daily = (
            temp
            .groupby(
                temp[
                    timestamp_col
                ].dt.date
            )[
                "carbon_numeric"
            ]
            .mean()
            .dropna()
        )

        for date, value in daily.items():

            carbon_trend.append({
                "date": str(date),
                "carbon":
                    round(
                        float(value),
                        2
                    )
            })

    # -------------------------
    # Region analysis
    # -------------------------

    carbon_by_region = []
    energy_by_region = []
    renewable_by_region = []

    if region_col:

        temp = df.copy()

        temp[
            "carbon_numeric"
        ] = carbon

        temp[
            "energy_numeric"
        ] = energy

        temp[
            "renewable_numeric"
        ] = renewable

        grouped = (
            temp
            .groupby(region_col)
            .agg(
                carbon=(
                    "carbon_numeric",
                    "mean"
                ),

                energy=(
                    "energy_numeric",
                    "mean"
                ),

                renewable=(
                    "renewable_numeric",
                    "mean"
                )
            )
            .reset_index()
        )

        for _, row in grouped.iterrows():

            region = str(
                row[region_col]
            )

            carbon_by_region.append({
                "region": region,
                "carbon":
                    clean_number(
                        row["carbon"]
                    )
            })

            energy_by_region.append({
                "region": region,
                "energy":
                    clean_number(
                        row["energy"]
                    )
            })

            renewable_by_region.append({
                "region": region,
                "renewable":
                    clean_number(
                        row["renewable"]
                    )
            })

    # -------------------------
    # High carbon tasks
    # -------------------------

    high_carbon_tasks = []

    if threshold is not None:

        temp = df.copy()

        temp[
            "_carbon"
        ] = carbon

        high = temp[
            temp["_carbon"] > threshold
        ].copy()

        high = high.sort_values(
            "_carbon",
            ascending=False
        ).head(15)

        for index, row in high.iterrows():

            task_id = (
                row.get(
                    "task_id",
                    f"Task-{index + 1}"
                )
            )

            high_carbon_tasks.append({
                "task_id": str(task_id),
                "carbon":
                    round(
                        float(row["_carbon"]),
                        2
                    ),
                "region":
                    str(
                        row.get(
                            region_col,
                            "-"
                        )
                    ),
                "duration":
                    clean_number(
                        row.get(
                            "duration_minutes"
                        )
                    )
            })

    return {

        "kpis": {

            "total_tasks":
                int(len(df)),

            "average_carbon":
                round(
                    float(
                        carbon.mean()
                    ),
                    2
                ),

            "average_energy":
                round(
                    float(
                        energy.mean()
                    ),
                    4
                ),

            "average_renewable":
                round(
                    float(
                        renewable.mean()
                    ),
                    2
                ),

            "high_carbon_tasks":
                high_count,

            "carbon_threshold_75":
                round(
                    threshold,
                    2
                )
                if threshold is not None
                else None
        },

        "carbon_trend":
            carbon_trend,

        "carbon_by_region":
            carbon_by_region,

        "energy_by_region":
            energy_by_region,

        "renewable_by_region":
            renewable_by_region,

        "high_carbon_tasks":
            high_carbon_tasks
    }


# ============================================================
# 7-DAY FORECAST
# ============================================================

@app.get("/forecast")
def forecast(days: int = 7):

    days = max(
        1,
        min(days, 7)
    )

    df = read_csv(MAIN_DATASET)

    carbon_col = find_column(
        df.columns,
        [
            "carbon_emission",
            "carbon"
        ]
    )

    timestamp_col = find_column(
        df.columns,
        [
            "timestamp",
            "date"
        ]
    )

    temp = df.copy()

    temp[
        timestamp_col
    ] = pd.to_datetime(
        temp[timestamp_col],
        errors="coerce"
    )

    temp[
        carbon_col
    ] = pd.to_numeric(
        temp[carbon_col],
        errors="coerce"
    )

    temp = temp.dropna(
        subset=[
            timestamp_col,
            carbon_col
        ]
    )

    daily = (
        temp
        .groupby(
            temp[
                timestamp_col
            ].dt.date
        )[carbon_col]
        .mean()
        .sort_index()
    )

    historical = []

    for date, value in daily.tail(30).items():

        historical.append({
            "date": str(date),
            "carbon":
                round(
                    float(value),
                    2
                )
        })

    if len(daily) >= 2:

        recent = daily.tail(
            min(14, len(daily))
        )

        x = np.arange(
            len(recent)
        )

        y = recent.values.astype(
            float
        )

        slope, intercept = np.polyfit(
            x,
            y,
            1
        )

        last_value = float(
            recent.iloc[-1]
        )

        last_date = pd.Timestamp(
            recent.index[-1]
        )

        forecast_values = []

        for i in range(
            1,
            days + 1
        ):

            predicted = (
                intercept
                +
                slope
                * (
                    len(recent) - 1 + i
                )
            )

            # Blend trend with recent
            # value for stability.
            predicted = (
                predicted * 0.60
                +
                last_value * 0.40
            )

            predicted = max(
                0,
                predicted
            )

            forecast_values.append({
                "date": str(
                    (
                        last_date
                        +
                        pd.Timedelta(
                            days=i
                        )
                    ).date()
                ),

                "carbon":
                    round(
                        float(predicted),
                        2
                    )
            })

    else:

        average = float(
            daily.mean()
        )

        last_date = (
            pd.Timestamp(
                daily.index[-1]
            )
        )

        forecast_values = []

        for i in range(
            1,
            days + 1
        ):

            forecast_values.append({
                "date": str(
                    (
                        last_date
                        +
                        pd.Timedelta(
                            days=i
                        )
                    ).date()
                ),

                "carbon":
                    round(
                        average,
                        2
                    )
            })

    return {

        "historical":
            historical,

        "forecast":
            forecast_values,

        "method":
            "14-day linear trend with recent-value stabilization"
    }


# ============================================================
# DATA CENTERS
# ============================================================

@app.get("/datacenters")
def datacenters():

    data = []

    for code, profile in REGION_PROFILES.items():

        data.append({

            "region_code":
                code,

            "region":
                profile[
                    "region_name"
                ],

            "data_center":
                profile[
                    "data_center"
                ],

            "carbon_intensity":
                profile[
                    "carbon_intensity"
                ],

            "renewable_percentage":
                profile[
                    "renewable_percentage"
                ],

            "pue":
                profile["pue"]
        })

    return {
        "data": data
    }


# ============================================================
# COST ANALYSIS
# ============================================================

@app.get("/cost-analysis")
def cost_analysis():

    df = read_csv(
        AWS_COST_DATASET
    )

    results = []

    for _, row in df.iterrows():

        region_code = str(
            row.get(
                "region_code",
                ""
            )
        )

        profile = REGION_PROFILES.get(
            region_code
        )

        if not profile:
            continue

        results.append({

            "region_code":
                region_code,

            "region_name":
                profile[
                    "region_name"
                ],

            "instance_type":
                str(
                    row.get(
                        "instance_type",
                        ""
                    )
                ),

            "hourly_cost_usd":
                clean_number(
                    row.get(
                        "on_demand_usd_per_hour"
                    )
                ),

            "monthly_estimate_usd":
                clean_number(
                    row.get(
                        "monthly_estimate_usd_730h"
                    )
                ),

            "carbon_intensity":
                profile[
                    "carbon_intensity"
                ],

            "renewable_percentage":
                profile[
                    "renewable_percentage"
                ]
        })

    return {
        "data": results
    }


# ============================================================
# ML INSIGHTS
# ============================================================

@app.get("/ml-insights")
def ml_insights():

    if model is None:

        return {
            "model":
                "RandomForestRegressor",

            "available":
                False,

            "r2":
                None,

            "mae":
                None,

            "rmse":
                None,

            "feature_importance":
                []
        }

    df = read_csv(
        MAIN_DATASET
    )

    X = df[FEATURES]
    y = df[TARGET]

    X_train, X_test, y_train, y_test = (
        train_test_split(
            X,
            y,
            test_size=0.20,
            random_state=42
        )
    )

    predictions = model.predict(
        X_test
    )

    r2 = r2_score(
        y_test,
        predictions
    )

    mae = mean_absolute_error(
        y_test,
        predictions
    )

    rmse = math.sqrt(
        mean_squared_error(
            y_test,
            predictions
        )
    )

    importance = getattr(
        model,
        "feature_importances_",
        []
    )

    feature_importance = []

    for feature, value in zip(
        FEATURES,
        importance
    ):

        feature_importance.append({

            "feature":
                feature,

            "importance":
                round(
                    float(value),
                    6
                )
        })

    feature_importance.sort(
        key=lambda x:
        x["importance"],
        reverse=True
    )

    return {

        "model":
            "RandomForestRegressor",

        "available":
            True,

        "training_rows_available":
            int(len(df)),

        "r2":
            round(float(r2), 4),

        "mae":
            round(float(mae), 4),

        "rmse":
            round(float(rmse), 4),

        "feature_importance":
            feature_importance
    }


# ============================================================
# UPLOADED CSV AUTOMATIC ANALYSIS
# ============================================================

@app.post("/upload-dataset")
async def upload_dataset(
    file: UploadFile = File(...)
):

    if not file.filename:

        raise HTTPException(
            status_code=400,
            detail="No file selected."
        )

    if not file.filename.lower().endswith(
        ".csv"
    ):

        raise HTTPException(
            status_code=400,
            detail="Only CSV files are supported."
        )

    safe_name = Path(
        file.filename
    ).name

    destination = (
        UPLOAD_DIR / safe_name
    )

    try:

        content = await file.read()

        with open(
            destination,
            "wb"
        ) as output:

            output.write(
                content
            )

        df = pd.read_csv(
            destination
        )

        # ------------------------------------
        # Detect useful columns automatically
        # ------------------------------------

        carbon_col = find_column(
            df.columns,
            [
                "carbon_emission",
                "carbon"
            ]
        )

        energy_col = find_column(
            df.columns,
            [
                "energy_kwh",
                "energy"
            ]
        )

        region_col = find_column(
            df.columns,
            [
                "region"
            ]
        )

        renewable_col = find_column(
            df.columns,
            [
                "renewable_percentage",
                "renewable"
            ]
        )

        # ------------------------------------
        # Missing values
        # ------------------------------------

        missing_total = int(
            df.isna().sum().sum()
        )

        missing_columns = []

        for column in df.columns:

            count = int(
                df[column].isna().sum()
            )

            if count > 0:

                missing_columns.append({

                    "column":
                        str(column),

                    "missing":
                        count
                })

        # ------------------------------------
        # Numeric summary
        # ------------------------------------

        numeric_columns = []

        for column in df.columns:

            numeric = pd.to_numeric(
                df[column],
                errors="coerce"
            )

            if numeric.notna().sum() > 0:

                numeric_columns.append({

                    "column":
                        str(column),

                    "average":
                        clean_number(
                            numeric.mean()
                        ),

                    "minimum":
                        clean_number(
                            numeric.min()
                        ),

                    "maximum":
                        clean_number(
                            numeric.max()
                        )
                })

        # ------------------------------------
        # Carbon analysis
        # ------------------------------------

        carbon_analysis = {

            "available":
                False,

            "column":
                carbon_col,

            "average":
                None,

            "threshold_75":
                None,

            "high_carbon_tasks":
                0
        }

        carbon_chart = []

        if carbon_col:

            carbon_values = pd.to_numeric(
                df[carbon_col],
                errors="coerce"
            ).dropna()

            if len(carbon_values) > 0:

                threshold = float(
                    np.percentile(
                        carbon_values,
                        75
                    )
                )

                high_count = int(
                    (
                        carbon_values
                        > threshold
                    ).sum()
                )

                carbon_analysis = {

                    "available":
                        True,

                    "column":
                        str(carbon_col),

                    "average":
                        round(
                            float(
                                carbon_values.mean()
                            ),
                            4
                        ),

                    "threshold_75":
                        round(
                            threshold,
                            4
                        ),

                    "high_carbon_tasks":
                        high_count
                }

                # Distribution chart
                bins = min(
                    10,
                    max(
                        3,
                        len(
                            carbon_values
                        )
                    )
                )

                counts, edges = np.histogram(
                    carbon_values,
                    bins=bins
                )

                for i in range(
                    len(counts)
                ):

                    carbon_chart.append({

                        "range":
                            (
                                f"{edges[i]:.1f}"
                                f" - "
                                f"{edges[i + 1]:.1f}"
                            ),

                        "count":
                            int(
                                counts[i]
                            )
                    })

        # ------------------------------------
        # Energy analysis
        # ------------------------------------

        energy_average = None

        if energy_col:

            values = pd.to_numeric(
                df[energy_col],
                errors="coerce"
            ).dropna()

            if len(values) > 0:

                energy_average = round(
                    float(
                        values.mean()
                    ),
                    4
                )

        # ------------------------------------
        # Region analysis
        # ------------------------------------

        region_analysis = []

        if region_col:

            grouped = (
                df.groupby(
                    region_col
                ).size()
                .sort_values(
                    ascending=False
                )
                .head(15)
            )

            for region, count in grouped.items():

                region_analysis.append({

                    "region":
                        str(region),

                    "tasks":
                        int(count)
                })

        # ------------------------------------
        # Preview
        # ------------------------------------

        preview_df = (
            df.head(10)
            .replace(
                {
                    np.nan: None
                }
            )
        )

        preview = (
            preview_df
            .to_dict(
                orient="records"
            )
        )

        return {

            "status":
                "success",

            "filename":
                safe_name,

            "rows":
                int(len(df)),

            "columns":
                int(len(df.columns)),

            "column_names":
                [
                    str(column)
                    for column in df.columns
                ],

            "numeric_columns":
                numeric_columns,

            "missing_total":
                missing_total,

            "missing_columns":
                missing_columns,

            "detected_columns": {

                "carbon":
                    str(carbon_col)
                    if carbon_col
                    else None,

                "energy":
                    str(energy_col)
                    if energy_col
                    else None,

                "region":
                    str(region_col)
                    if region_col
                    else None,

                "renewable":
                    str(renewable_col)
                    if renewable_col
                    else None
            },

            "carbon_analysis":
                carbon_analysis,

            "energy_average":
                energy_average,

            "region_analysis":
                region_analysis,

            "carbon_chart":
                carbon_chart,

            "preview":
                preview
        }

    except Exception as exc:

        raise HTTPException(
            status_code=400,
            detail=f"CSV analysis failed: {exc}"
        )


# ============================================================
# REPORT
# ============================================================

@app.get("/report-summary")
def report_summary():

    analytics_data = analytics()

    ml_data = ml_insights()

    return {

        "title":
            "CarbonShift Sustainability Report",

        "generated_at":
            datetime.now().strftime(
                "%d %b %Y %H:%M"
            ),

        "analytics":
            analytics_data,

        "ml_insights":
            ml_data,

        "scheduler": {

            "carbon_weight":
                SETTINGS[
                    "carbon_weight"
                ],

            "cost_weight":
                SETTINGS[
                    "cost_weight"
                ],

            "description":
                "Carbon-aware workload scheduling using carbon, cloud cost and deadline feasibility."
        },

        "features": [

            "Carbon emission prediction",

            "Carbon-aware scheduling",

            "High-carbon task detection",

            "75th percentile analysis",

            "AWS regional environmental profiles",

            "7-day carbon forecasting",

            "Uploaded CSV automatic analysis",

            "Cloud cost comparison",

            "Machine learning evaluation"
        ]
    }


# ============================================================
# SETTINGS
# ============================================================

@app.get("/settings")
def get_settings():

    return SETTINGS


@app.post("/settings")
def update_settings(
    settings: SettingsRequest
):

    global SETTINGS

    data = settings.model_dump()

    total = (
        data["carbon_weight"]
        +
        data["cost_weight"]
    )

    if abs(total - 1.0) > 0.001:

        raise HTTPException(
            status_code=400,
            detail="Carbon weight and cost weight must total 100%."
        )

    SETTINGS.update(data)

    save_settings(
        SETTINGS
    )

    return {

        "status":
            "success",

        "settings":
            SETTINGS
    }


# ============================================================
# ACTIVITY HISTORY
# ============================================================

@app.get("/history")
def get_history():

    if not HISTORY_PATH.exists():

        return {
            "history": []
        }

    try:

        with open(
            HISTORY_PATH,
            "r",
            encoding="utf-8"
        ) as file:

            return {
                "history":
                    json.load(file)
            }

    except Exception:

        return {
            "history": []
        }


@app.post("/history")
def add_history(item: dict):

    history = []

    if HISTORY_PATH.exists():

        try:

            with open(
                HISTORY_PATH,
                "r",
                encoding="utf-8"
            ) as file:

                history = json.load(
                    file
                )

        except Exception:
            history = []

    history.append({

        "time":
            datetime.now().isoformat(),

        **item

    })

    history = history[-50:]

    with open(
        HISTORY_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            history,
            file,
            indent=4
        )

    return {
        "status": "success"
    }


@app.post("/reset-history")
def reset_history():

    try:

        if HISTORY_PATH.exists():

            HISTORY_PATH.unlink()

        return {
            "status":
                "success",

            "message":
                "Activity history reset successfully."
        }

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=f"Could not reset history: {exc}"
        )


# ============================================================
# FRONTEND
# ============================================================

if FRONTEND_PATH.exists():

    app.mount(
        "/",
        StaticFiles(
            directory=str(
                FRONTEND_PATH
            ),
            html=True
        ),
        name="frontend"
    )