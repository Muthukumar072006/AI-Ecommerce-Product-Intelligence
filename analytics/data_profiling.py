import sys
import os

import pandas as pd
import numpy as np
import mysql.connector

# Project root path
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
# LOAD TABLES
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
# DATA PROFILING
# =========================================

print("\n" + "=" * 60)
print("          E-COMMERCE DATA PROFILING")
print("=" * 60)


for table_name, df in data.items():

    print("\n")
    print("=" * 60)
    print(f"TABLE: {table_name.upper()}")
    print("=" * 60)

    # Shape
    print("\n📐 Shape")
    print(f"Rows    : {df.shape[0]}")
    print(f"Columns : {df.shape[1]}")

    # Columns
    print("\n📋 Columns")
    print(list(df.columns))

    # Data types
    print("\n🔤 Data Types")
    print(df.dtypes)

    # Missing values
    print("\n❓ Missing Values")
    missing = df.isnull().sum()

    print(missing[missing > 0])

    if missing.sum() == 0:
        print("No missing values")

    # Duplicate rows
    print("\n♻️ Duplicate Rows")
    duplicates = df.duplicated().sum()
    print(duplicates)

    # Numeric summary
    numeric_columns = df.select_dtypes(
        include=np.number
    ).columns

    if len(numeric_columns) > 0:

        print("\n📊 Numeric Summary")

        print(
            df[numeric_columns].describe()
        )

    # Unique values
    print("\n🔢 Unique Values")

    for column in df.columns:

        print(
            f"{column}: "
            f"{df[column].nunique()} unique"
        )

    # Sample records
    print("\n👀 Sample Records")

    print(
        df.head(3).to_string(index=False)
    )


# =========================================
# COMPLETED
# =========================================

print("\n")
print("=" * 60)
print("✅ DATA PROFILING COMPLETED")
print("=" * 60)