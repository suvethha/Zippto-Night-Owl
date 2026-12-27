
# ============================================================
# PROJECT: ZIPPTO NIGHT OWL
# FILE: 01_data_exploration.py
# PHASE: DATA EXPLORATION AND PROFILING
# ============================================================
import sys
from contextlib import redirect_stdout, redirect_stderr

output_file = open("data_exploration.txt", "a", encoding="utf-8")

sys.stdout = output_file
sys.stderr = output_file

import pandas as pd
import numpy as np
import json
import os

# ============================================================
# 1. LOAD ALL DATASETS
# ============================================================

print("=" * 70)
print("             ZIPPTO NIGHT OWL - DATA EXPLORATION")
print("=" * 70)

orders = pd.read_csv("data/orders.csv")
customers = pd.read_csv("data/customers.csv")
stores = pd.read_csv("data/stores.csv")
riders = pd.read_csv("data/riders.csv")

experiment = pd.read_csv(
    "data/experiment_assignment.csv"
)

rider_cost = pd.read_csv(
    "data/cost_rider_by_hour.csv"
)

with open("data/cost_sheet.json", "r") as file:
    cost_sheet = json.load(file)


# Store datasets in a dictionary
datasets = {
    "Orders": orders,
    "Customers": customers,
    "Stores": stores,
    "Riders": riders,
    "Experiment Assignment": experiment,
    "Rider Cost by Hour": rider_cost
}


# ============================================================
# 2. BASIC DATASET OVERVIEW
# ============================================================

print("\n1. DATASET OVERVIEW")
print("-" * 70)

for name, data in datasets.items():

    print(f"\n{name}")

    print("Rows:", data.shape[0])
    print("Columns:", data.shape[1])

    print("Column Names:")
    print(data.columns.tolist())


# ============================================================
# 3. DATA TYPES AND INFORMATION
# ============================================================

print("\n2. DATA TYPES AND INFORMATION")
print("-" * 70)

for name, data in datasets.items():

    print(f"\n{name.upper()}")

    print(data.info())


# ============================================================
# 4. MISSING VALUE ANALYSIS
# ============================================================

print("\n3. MISSING VALUE ANALYSIS")
print("-" * 70)

missing_report = []

for name, data in datasets.items():

    for column in data.columns:

        missing_count = data[column].isnull().sum()

        missing_percentage = (
            data[column].isnull().mean() * 100
        )

        missing_report.append({
            "Dataset": name,
            "Column": column,
            "Missing_Count": missing_count,
            "Missing_Percentage": round(
                missing_percentage, 2
            )
        })

missing_df = pd.DataFrame(missing_report)

print(
    missing_df[
        missing_df["Missing_Count"] > 0
    ].to_string(index=False)
)


# ============================================================
# 5. DUPLICATE ANALYSIS
# ============================================================

print("\n4. DUPLICATE ANALYSIS")
print("-" * 70)

for name, data in datasets.items():

    print(f"\n{name}")

    print(
        "Completely duplicated rows:",
        data.duplicated().sum()
    )

    # Check likely primary key
    possible_keys = [
        "order_id",
        "customer_id",
        "store_id",
        "rider_id",
        "hour"
    ]

    for key in possible_keys:

        if key in data.columns:

            print(
                f"Repeated {key}:",
                data[key].duplicated().sum()
            )


# ============================================================
# 6. CATEGORICAL VALUE ANALYSIS
# ============================================================

print("\n5. CATEGORICAL VALUE ANALYSIS")
print("-" * 70)

for name, data in datasets.items():

    print(f"\n{name.upper()}")

    categorical_columns = data.select_dtypes(
        include=["object", "category", "string"]
    ).columns

    for column in categorical_columns:

        print(f"\nColumn: {column}")

        print("Unique values:", data[column].nunique())

        print(
            data[column].value_counts(
                dropna=False
            ).head(20)
        )


# ============================================================
# 7. NUMERICAL ANALYSIS
# ============================================================

print("\n6. NUMERICAL ANALYSIS")
print("-" * 70)

for name, data in datasets.items():

    print(f"\n{name.upper()}")

    numerical_data = data.select_dtypes(
        include=np.number
    )

    if not numerical_data.empty:

        print(numerical_data.describe().T)


# ============================================================
# 8. ORDER STATUS ANALYSIS
# ============================================================

print("\n7. ORDER STATUS ANALYSIS")
print("-" * 70)

print(orders["status"].value_counts(dropna=False))


# ============================================================
# 9. CITY ANALYSIS
# ============================================================

print("\n8. CITY ANALYSIS")
print("-" * 70)

for name, data in datasets.items():

    if "city" in data.columns:

        print(f"\n{name}")

        print(
            data["city"].value_counts(
                dropna=False
            )
        )


# ============================================================
# 10. TIMESTAMP ANALYSIS
# ============================================================

print("\n9. TIMESTAMP ANALYSIS")
print("-" * 70)

for column in orders.columns:

    if "time" in column.lower() or "date" in column.lower():

        print(f"\nColumn: {column}")

        print("Sample values:")

        print(
            orders[column].head(10).to_string(
                index=False
            )
        )


# ============================================================
# 11. SOURCE SYSTEM ANALYSIS
# ============================================================

print("\n10. SOURCE SYSTEM ANALYSIS")
print("-" * 70)

if "source_system" in orders.columns:

    print(
        orders["source_system"].value_counts(
            dropna=False
        )
    )


# ============================================================
# 12. EXPERIMENT GROUP ANALYSIS
# ============================================================

print("\n11. EXPERIMENT GROUP ANALYSIS")
print("-" * 70)

if "experiment_group" in experiment.columns:

    print(
        experiment["experiment_group"].value_counts(
            dropna=False
        )
    )


# ============================================================
# 13. COST SHEET ANALYSIS
# ============================================================

print("\n12. COST SHEET ANALYSIS")
print("-" * 70)

for key, value in cost_sheet.items():

    print(f"{key}: {value}")


# ============================================================
# 14. DATA RELATIONSHIP ANALYSIS
# ============================================================

print("\n13. DATA RELATIONSHIP ANALYSIS")
print("-" * 70)

relationship_checks = [
    ("Orders", orders, "customer_id",
     "Customers", customers, "customer_id"),

    ("Orders", orders, "store_id",
     "Stores", stores, "store_id"),

    ("Orders", orders, "rider_id",
     "Riders", riders, "rider_id"),

    ("Customers", customers, "customer_id",
     "Experiment", experiment, "customer_id")
]

for left_name, left_df, left_key, right_name, right_df, right_key in relationship_checks:

    if left_key in left_df.columns and right_key in right_df.columns:

        left_ids = set(left_df[left_key].dropna())
        right_ids = set(right_df[right_key].dropna())

        unmatched = left_ids - right_ids

        print(
            f"\n{left_name} to {right_name}"
        )

        print("Unique IDs in left table:", len(left_ids))
        print("Unique IDs in right table:", len(right_ids))
        print("Unmatched IDs:", len(unmatched))


# ============================================================
# 15. FINAL DATASET SUMMARY
# ============================================================

print("\n" + "=" * 70)
print("                  FINAL DATASET SUMMARY")
print("=" * 70)

for name, data in datasets.items():

    print(
        f"{name}: {data.shape[0]} rows, "
        f"{data.shape[1]} columns"
    )

print("\nCost sheet loaded successfully.")

print("\nDATA EXPLORATION COMPLETED!")
print("=" * 70)


# ============================================================
# 16. EXPORT MISSING VALUE REPORT
# ============================================================

os.makedirs("output", exist_ok=True)

missing_df.to_csv(
    "output/missing_value_report.csv",
    index=False
)

print("\nMissing value report saved successfully.")

output_file.close()