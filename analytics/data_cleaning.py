import sys
import os

import pandas as pd
import numpy as np
import mysql.connector

# =========================================
# PROJECT ROOT PATH
# =========================================

sys.path.append(
    os.path.dirname(
        os.path.dirname(
            os.path.abspath(__file__)
        )
    )
)

from config import DB_CONFIG


# =========================================
# DATABASE CONNECTION
# =========================================

def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


# =========================================
# LOAD DATA FROM MYSQL
# =========================================

connection = get_connection()

tables = {
    "users": "SELECT * FROM users",
    "products": "SELECT * FROM products",
    "orders": "SELECT * FROM orders",
    "order_items": "SELECT * FROM order_items",
    "reviews": "SELECT * FROM reviews",
    "user_activity": "SELECT * FROM user_activity",
    "cart_items": "SELECT * FROM cart_items",
    "demand_history": "SELECT * FROM demand_history",
    "demand_predictions": "SELECT * FROM demand_predictions"
}

data = {}

for table_name, query in tables.items():

    data[table_name] = pd.read_sql(
        query,
        connection
    )

connection.close()


# =========================================
# DATA CLEANING
# =========================================

print("\n" + "=" * 60)
print("          DATA CLEANING STARTED")
print("=" * 60)


# -----------------------------------------
# 1. Remove duplicate rows
# -----------------------------------------

for table_name in data:

    before = len(data[table_name])

    data[table_name] = data[table_name].drop_duplicates()

    after = len(data[table_name])

    print(
        f"\n{table_name}: "
        f"{before - after} duplicate rows removed"
    )


# -----------------------------------------
# 2. Convert date columns
# -----------------------------------------

date_columns = {
    "users": ["created_at"],
    "orders": ["order_date"],
    "reviews": ["review_date"],
    "user_activity": ["activity_date"],
    "cart_items": ["added_at"],
    "demand_history": ["sale_date"],
    "demand_predictions": [
        "prediction_date",
        "created_at"
    ]
}

for table_name, columns in date_columns.items():

    for column in columns:

        if column in data[table_name].columns:

            data[table_name][column] = pd.to_datetime(
                data[table_name][column],
                errors="coerce"
            )


# -----------------------------------------
# 3. Clean text columns
# -----------------------------------------

text_columns = {
    "users": ["name", "email"],
    "products": [
        "title",
        "category",
        "description"
    ],
    "orders": ["order_status"],
    "reviews": [
        "review_text",
        "sentiment"
    ],
    "user_activity": ["activity_type"]
}

for table_name, columns in text_columns.items():

    for column in columns:

        if column in data[table_name].columns:

            data[table_name][column] = (
                data[table_name][column]
                .astype("string")
                .str.strip()
            )


# -----------------------------------------
# 4. Numeric validation
# -----------------------------------------

numeric_columns = {
    "products": [
        "price",
        "rating",
        "stock"
    ],
    "orders": [
        "total_amount"
    ],
    "order_items": [
        "quantity",
        "price"
    ],
    "reviews": [
        "rating"
    ],
    "cart_items": [
        "quantity"
    ],
    "demand_history": [
        "quantity_sold"
    ],
    "demand_predictions": [
        "predicted_demand"
    ]
}

for table_name, columns in numeric_columns.items():

    for column in columns:

        if column in data[table_name].columns:

            data[table_name][column] = pd.to_numeric(
                data[table_name][column],
                errors="coerce"
            )


# =========================================
# 5. VALIDATION CHECKS
# =========================================

print("\n" + "=" * 60)
print("          CLEANING VALIDATION")
print("=" * 60)


for table_name, df in data.items():

    print(f"\n📋 {table_name.upper()}")

    print(f"Rows: {len(df)}")

    print(
        f"Missing values: "
        f"{df.isnull().sum().sum()}"
    )

    print(
        f"Duplicate rows: "
        f"{df.duplicated().sum()}"
    )


# =========================================
# 6. BUSINESS RULE VALIDATION
# =========================================

print("\n" + "=" * 60)
print("          BUSINESS RULE CHECKS")
print("=" * 60)


# Product price
invalid_price = (
    data["products"]["price"] < 0
).sum()

print(
    f"\n❌ Products with negative price: "
    f"{invalid_price}"
)


# Product rating
invalid_rating = (
    (data["products"]["rating"] < 0) |
    (data["products"]["rating"] > 5)
).sum()

print(
    f"❌ Products with invalid rating: "
    f"{invalid_rating}"
)


# Product stock
invalid_stock = (
    data["products"]["stock"] < 0
).sum()

print(
    f"❌ Products with negative stock: "
    f"{invalid_stock}"
)


# Order quantity
invalid_quantity = (
    data["order_items"]["quantity"] <= 0
).sum()

print(
    f"❌ Order items with invalid quantity: "
    f"{invalid_quantity}"
)


# Review rating
invalid_review_rating = (
    (data["reviews"]["rating"] < 1) |
    (data["reviews"]["rating"] > 5)
).sum()

print(
    f"❌ Reviews with invalid rating: "
    f"{invalid_review_rating}"
)


# Demand quantity
invalid_demand = (
    data["demand_history"]["quantity_sold"] < 0
).sum()

print(
    f"❌ Demand history with negative quantity: "
    f"{invalid_demand}"
)


# =========================================
# COMPLETED
# =========================================

print("\n" + "=" * 60)
print("✅ DATA CLEANING COMPLETED")
print("=" * 60)