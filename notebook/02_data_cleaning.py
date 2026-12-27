
# ============================================================
# ZIPPTO NIGHT OWL
# FILE: 02_data_cleaning.py
# PURPOSE: CLEAN ALL SOURCE DATASETS
# ============================================================
import sys

output_file = open("cleaning_output.txt", "w", encoding="utf-8")
sys.stdout = output_file

import pandas as pd
import numpy as np
import json
import os

# ------------------------------------------------------------
# 1. FOLDER SETUP
# ------------------------------------------------------------

DATA_PATH = "data"
OUTPUT_PATH = "output"

os.makedirs(OUTPUT_PATH, exist_ok=True)

quality_report = []

def log_quality(dataset, issue, before, after, action):
    quality_report.append({
        "Dataset": dataset,
        "Issue": issue,
        "Before": before,
        "After": after,
        "Action": action
    })


# ------------------------------------------------------------
# 2. COMMON CITY STANDARDIZATION
# ------------------------------------------------------------

city_mapping = {
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "bengaluru": "Bengaluru",
    "bombay": "Mumbai",
    "mumbai": "Mumbai",
    "gurgaon": "Gurugram",
    "gurugram": "Gurugram",
    "hyd": "Hyderabad",
    "hyderabad": "Hyderabad"
}

def standardize_city(series):
    normalized = (
        series.astype("string")
        .str.strip()
        .str.lower()
    )
    return normalized.map(city_mapping)


print("=" * 65)
print("ZIPPTO NIGHT OWL - DATA CLEANING")
print("=" * 65)


# ============================================================
# 3. ORDERS DATASET
# ============================================================

orders = pd.read_csv(f"{DATA_PATH}/orders.csv")

raw_order_count = len(orders)

print("\n1. CLEANING ORDERS")
print("-" * 50)

# Standardize text columns
for col in ["city", "status", "source_system"]:
    orders[col] = orders[col].astype("string").str.strip()

orders["status"] = orders["status"].str.upper()
orders["source_system"] = orders["source_system"].str.lower()

# Count UTC source rows BEFORE cleaning
raw_utc_count = int(
    orders["source_system"].eq("legacy_pos").sum()
)

# Normalize test flag without treating missing as False
orders["is_test"] = (
    orders["is_test"].astype("string")
    .str.strip().str.lower()
    .map({"true": True, "false": False})
)

# Standardize cities
orders["city"] = standardize_city(orders["city"])

# Duplicate handling
# Retain the first record for each order ID.
duplicate_count = int(orders["order_id"].duplicated().sum())

orders = orders.drop_duplicates(
    subset="order_id",
    keep="first"
).copy()

log_quality(
    "Orders",
    "Duplicate order IDs",
    raw_order_count,
    len(orders),
    "Kept first record per order ID; review duplicate conflicts"
)

# Correct timestamps using source system
orders["created_at_ist"] = pd.NaT

app_mask = orders["source_system"].eq("app")
utc_mask = orders["source_system"].eq("legacy_pos")

# App timestamps are already IST
orders.loc[app_mask, "created_at_ist"] = pd.to_datetime(
    orders.loc[app_mask, "created_at"],
    errors="coerce"
)

# Legacy timestamps are UTC
orders.loc[utc_mask, "created_at_ist"] = (
    pd.to_datetime(
        orders.loc[utc_mask, "created_at"],
        errors="coerce",
        utc=True
    )
    .dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)

log_quality(
    "Orders",
    "UTC timestamps in raw data",
    raw_utc_count,
    raw_utc_count,
    "Legacy POS timestamps converted to IST"
)

# Remove test orders
test_count = int(orders["is_test"].eq(True).sum())

orders = orders[orders["is_test"].eq(False)].copy()

log_quality(
    "Orders",
    "Test orders",
    len(orders) + test_count,
    len(orders),
    "Excluded records marked as test orders"
)

# Separate refunds
refunds = orders[
    orders["status"].eq("REFUNDED")
].copy()

refunds["original_order_id"] = (
    refunds["order_id"]
    .str.replace(r"-R$", "", regex=True)
)

refunds["refund_amount"] = refunds["gmv"].abs()

refunds_by_order = (
    refunds.groupby("original_order_id", as_index=False)
    ["refund_amount"].sum()
)

# Delivered orders only
clean_orders = orders[
    orders["status"].eq("DELIVERED")
].copy()

delivered_count = len(clean_orders)

# Link refunds
clean_orders = clean_orders.merge(
    refunds_by_order,
    left_on="order_id",
    right_on="original_order_id",
    how="left",
    validate="one_to_one"
)

clean_orders["refund_amount"] = (
    clean_orders["refund_amount"].fillna(0)
)

clean_orders.drop(
    columns="original_order_id",
    inplace=True
)

# Time features
clean_orders["order_date"] = (
    clean_orders["created_at_ist"].dt.date
)

clean_orders["order_hour"] = (
    clean_orders["created_at_ist"].dt.hour
)

clean_orders["hour_band"] = np.where(
    clean_orders["order_hour"].between(0, 3),
    "Night",
    "Day"
)

clean_orders["net_gmv"] = (
    clean_orders["gmv"] - clean_orders["refund_amount"]
)

clean_orders["since_launch"] = (
    clean_orders["created_at_ist"]
    >= pd.Timestamp("2026-09-28 00:00:00")
)

log_quality(
    "Orders",
    "Delivered orders",
    len(orders),
    len(clean_orders),
    "Retained DELIVERED records only"
)

print("Raw orders:", raw_order_count)
print("Duplicate rows removed:", duplicate_count)
print("Raw UTC timestamp rows:", raw_utc_count)
print("Test orders removed:", test_count)
print("Refund records:", len(refunds))
print("Delivered orders:", delivered_count)


# ============================================================
# 4. CUSTOMERS DATASET
# ============================================================

customers = pd.read_csv(f"{DATA_PATH}/customers.csv")

print("\n2. CLEANING CUSTOMERS")
print("-" * 50)

customers["customer_id"] = (
    customers["customer_id"].astype("string").str.strip()
)

if "city" in customers.columns:
    customers["city"] = standardize_city(customers["city"])

for col in customers.columns:
    if "date" in col.lower():
        customers[col] = pd.to_datetime(
            customers[col],
            errors="coerce"
        )

customer_duplicates = customers["customer_id"].duplicated().sum()

customers = customers.drop_duplicates(
    subset="customer_id",
    keep="first"
).copy()

log_quality(
    "Customers",
    "Duplicate customer IDs",
    len(customers) + customer_duplicates,
    len(customers),
    "Kept one customer record per ID"
)

print("Customer records:", len(customers))
print("Duplicates removed:", customer_duplicates)


# ============================================================
# 5. STORES DATASET
# ============================================================

stores = pd.read_csv(f"{DATA_PATH}/stores.csv")

print("\n3. CLEANING STORES")
print("-" * 50)

stores["store_id"] = (
    stores["store_id"].astype("string").str.strip()
)

if "city" in stores.columns:
    stores["city"] = standardize_city(stores["city"])

store_duplicates = stores["store_id"].duplicated().sum()

stores = stores.drop_duplicates(
    subset="store_id",
    keep="first"
).copy()

log_quality(
    "Stores",
    "Duplicate store IDs",
    len(stores) + store_duplicates,
    len(stores),
    "Kept one store record per ID"
)

print("Store records:", len(stores))
print("Duplicates removed:", store_duplicates)


# ============================================================
# 6. RIDERS DATASET
# ============================================================

riders = pd.read_csv(f"{DATA_PATH}/riders.csv")

print("\n4. CLEANING RIDERS")
print("-" * 50)

riders["rider_id"] = (
    riders["rider_id"].astype("string").str.strip()
)

if "city" in riders.columns:
    riders["city"] = standardize_city(riders["city"])

rider_duplicates = riders["rider_id"].duplicated().sum()

riders = riders.drop_duplicates(
    subset="rider_id",
    keep="first"
).copy()

log_quality(
    "Riders",
    "Duplicate rider IDs",
    len(riders) + rider_duplicates,
    len(riders),
    "Kept one rider record per ID"
)

print("Rider records:", len(riders))
print("Duplicates removed:", rider_duplicates)


# ============================================================
# 7. EXPERIMENT ASSIGNMENT
# ============================================================

experiment = pd.read_csv(
    f"{DATA_PATH}/experiment_assignment.csv"
)

print("\n5. CLEANING EXPERIMENT ASSIGNMENT")
print("-" * 50)

experiment["customer_id"] = (
    experiment["customer_id"].astype("string").str.strip()
)

experiment["experiment_group"] = (
    experiment["experiment_group"]
    .astype("string").str.strip().str.lower()
)

experiment["assigned_at"] = pd.to_datetime(
    experiment["assigned_at"],
    errors="coerce"
)

experiment_duplicates = (
    experiment["customer_id"].duplicated().sum()
)

experiment = experiment.drop_duplicates(
    subset="customer_id",
    keep="first"
).copy()

log_quality(
    "Experiment",
    "Duplicate customer assignments",
    len(experiment) + experiment_duplicates,
    len(experiment),
    "Kept one assignment per customer"
)

print("Experiment records:", len(experiment))
print("Duplicates removed:", experiment_duplicates)
print(experiment["experiment_group"].value_counts(dropna=False))


# ============================================================
# 8. RIDER COST BY HOUR
# ============================================================

rider_cost = pd.read_csv(
    f"{DATA_PATH}/cost_rider_by_hour.csv"
)

print("\n6. CLEANING RIDER COST")
print("-" * 50)

rider_cost["hour"] = pd.to_numeric(
    rider_cost["hour"],
    errors="coerce"
)

rider_cost_duplicates = rider_cost["hour"].duplicated().sum()

rider_cost = rider_cost.drop_duplicates(
    subset="hour",
    keep="first"
).copy()

log_quality(
    "Rider Costs",
    "Duplicate hourly cost records",
    len(rider_cost) + rider_cost_duplicates,
    len(rider_cost),
    "Kept one record per hour; review conflicting costs"
)

print("Rider cost records:", len(rider_cost))
print("Duplicates removed:", rider_cost_duplicates)


# ============================================================
# 9. COST SHEET
# ============================================================

print("\n7. LOADING COST SHEET")
print("-" * 50)

with open(f"{DATA_PATH}/cost_sheet.json", "r") as file:
    cost_sheet = json.load(file)

print(json.dumps(cost_sheet, indent=4))


# ============================================================
# 10. RELATIONSHIP VALIDATION
# ============================================================

print("\n8. RELATIONSHIP VALIDATION")
print("-" * 50)

relationships = [
    ("customer_id", customers, "Customer"),
    ("store_id", stores, "Store"),
    ("rider_id", riders, "Rider")
]

for key, dimension, label in relationships:

    if key in clean_orders.columns and key in dimension.columns:

        valid_ids = set(dimension[key].dropna())

        unmatched = (
            ~clean_orders[key].isin(valid_ids)
        ).sum()

        print(f"Orders with unmatched {label} IDs:", unmatched)


# ============================================================
# 11. SAVE CLEANED FILES
# ==============================================================

clean_orders.to_csv(
    f"{OUTPUT_PATH}/clean_orders.csv",
    index=False
)

customers.to_csv(
    f"{OUTPUT_PATH}/clean_customers.csv",
    index=False
)

stores.to_csv(
    f"{OUTPUT_PATH}/clean_stores.csv",
    index=False
)

riders.to_csv(
    f"{OUTPUT_PATH}/clean_riders.csv",
    index=False
)

experiment.to_csv(
    f"{OUTPUT_PATH}/clean_experiment_assignment.csv",
    index=False
)

rider_cost.to_csv(
    f"{OUTPUT_PATH}/clean_cost_rider_by_hour.csv",
    index=False
)

refunds.to_csv(
    f"{OUTPUT_PATH}/clean_refunds.csv",
    index=False
)

refunds_by_order.to_csv(
    f"{OUTPUT_PATH}/refunds_by_order.csv",
    index=False
)

with open(
    f"{OUTPUT_PATH}/clean_cost_sheet.json",
    "w"
) as file:
    json.dump(cost_sheet, file, indent=4)


# ============================================================
# 12. DATA QUALITY REPORT
# ============================================================

quality_df = pd.DataFrame(quality_report)

quality_df.to_csv(
    f"{OUTPUT_PATH}/data_quality_report.csv",
    index=False
)


# ============================================================
# 13. FINAL SUMMARY
# ============================================================

print("\n" + "=" * 65)
print("FINAL DATA CLEANING SUMMARY")
print("=" * 65)

print("Raw orders:", raw_order_count)
print("Duplicate order rows removed:", duplicate_count)
print("Raw UTC rows:", raw_utc_count)
print("Test orders removed:", test_count)
print("Refund records:", len(refunds))
print("Final delivered orders:", len(clean_orders))

print("\nCity distribution:")
print(clean_orders["city"].value_counts(dropna=False))

print("\nNight vs Day:")
print(clean_orders["hour_band"].value_counts())

print("\nAll cleaned files saved in output folder.")

print("=" * 65)

output_file.close()