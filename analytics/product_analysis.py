import sys
import os

import pandas as pd
import numpy as np
import mysql.connector

sys.path.append(
    os.path.dirname(
        os.path.dirname(
            os.path.abspath(__file__)
        )
    )
)

from config import DB_CONFIG


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


# ==========================================
# LOAD PRODUCT DATA
# ==========================================

connection = get_connection()

query = """
    SELECT
        product_id,
        title,
        category,
        price,
        rating,
        stock
    FROM products
"""

df = pd.read_sql(query, connection)

connection.close()


# ==========================================
# DATA PREPARATION
# ==========================================

df["price"] = pd.to_numeric(
    df["price"],
    errors="coerce"
)

df["rating"] = pd.to_numeric(
    df["rating"],
    errors="coerce"
)

df["stock"] = pd.to_numeric(
    df["stock"],
    errors="coerce"
)


# ==========================================
# PRODUCT ANALYSIS
# ==========================================

print("\n" + "=" * 70)
print("              PRODUCT ANALYSIS")
print("=" * 70)


# ------------------------------------------
# 1. CATEGORY DISTRIBUTION
# ------------------------------------------

print("\n📦 1. PRODUCT COUNT BY CATEGORY")
print("-" * 70)

category_count = (
    df.groupby("category")
      .size()
      .sort_values(ascending=False)
)

print(category_count)


# ------------------------------------------
# 2. AVERAGE PRICE BY CATEGORY
# ------------------------------------------

print("\n💰 2. AVERAGE PRICE BY CATEGORY")
print("-" * 70)

avg_price = (
    df.groupby("category")["price"]
      .mean()
      .sort_values(ascending=False)
)

print(avg_price.round(2))


# ------------------------------------------
# 3. AVERAGE RATING BY CATEGORY
# ------------------------------------------

print("\n⭐ 3. AVERAGE RATING BY CATEGORY")
print("-" * 70)

avg_rating = (
    df.groupby("category")["rating"]
      .mean()
      .sort_values(ascending=False)
)

print(avg_rating.round(2))


# ------------------------------------------
# 4. TOTAL STOCK BY CATEGORY
# ------------------------------------------

print("\n📊 4. TOTAL STOCK BY CATEGORY")
print("-" * 70)

stock_by_category = (
    df.groupby("category")["stock"]
      .sum()
      .sort_values(ascending=False)
)

print(stock_by_category)


# ------------------------------------------
# 5. TOP RATED PRODUCTS
# ------------------------------------------

print("\n🏆 5. TOP RATED PRODUCTS")
print("-" * 70)

top_rated = (
    df.sort_values(
        by="rating",
        ascending=False
    )
    [["product_id", "title", "category", "rating", "price"]]
    .head(10)
)

print(top_rated.to_string(index=False))


# ------------------------------------------
# 6. MOST EXPENSIVE PRODUCTS
# ------------------------------------------

print("\n💎 6. MOST EXPENSIVE PRODUCTS")
print("-" * 70)

most_expensive = (
    df.sort_values(
        by="price",
        ascending=False
    )
    [["product_id", "title", "category", "price", "rating"]]
    .head(10)
)

print(most_expensive.to_string(index=False))


# ------------------------------------------
# 7. LOW STOCK PRODUCTS
# ------------------------------------------

print("\n⚠️ 7. LOW STOCK PRODUCTS")
print("-" * 70)

low_stock = (
    df[df["stock"] <= 10]
    .sort_values(
        by="stock",
        ascending=True
    )
    [["product_id", "title", "category", "stock", "price"]]
)

print(low_stock.to_string(index=False))


# ==========================================
# OVERALL PRODUCT INSIGHTS
# ==========================================

print("\n" + "=" * 70)
print("              OVERALL PRODUCT INSIGHTS")
print("=" * 70)

print(f"\nTotal Products      : {len(df)}")
print(f"Total Categories    : {df['category'].nunique()}")
print(f"Average Price       : ${df['price'].mean():.2f}")
print(f"Average Rating      : {df['rating'].mean():.2f}")
print(f"Total Stock         : {df['stock'].sum()}")


# Highest product category

most_common_category = category_count.idxmax()

print(
    f"\n📌 Most Popular Product Category: "
    f"{most_common_category}"
)


# Highest rated category

best_rated_category = avg_rating.idxmax()

print(
    f"⭐ Highest Rated Category: "
    f"{best_rated_category}"
)


# Highest stock category

highest_stock_category = stock_by_category.idxmax()

print(
    f"📦 Highest Stock Category: "
    f"{highest_stock_category}"
)


print("\n" + "=" * 70)
print("✅ PRODUCT ANALYSIS COMPLETED")
print("=" * 70)