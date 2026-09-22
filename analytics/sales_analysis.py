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
# LOAD SALES DATA
# ==========================================

connection = get_connection()

query = """
    SELECT
        o.order_id,
        o.user_id,
        o.order_date,
        o.total_amount,
        o.order_status,
        oi.product_id,
        oi.quantity,
        oi.price,
        p.title,
        p.category
    FROM orders o
    JOIN order_items oi
        ON o.order_id = oi.order_id
    LEFT JOIN products p
        ON oi.product_id = p.product_id
"""

df = pd.read_sql(query, connection)

connection.close()


# ==========================================
# DATA PREPARATION
# ==========================================

df["order_date"] = pd.to_datetime(
    df["order_date"],
    errors="coerce"
)

df["total_amount"] = pd.to_numeric(
    df["total_amount"],
    errors="coerce"
)

df["quantity"] = pd.to_numeric(
    df["quantity"],
    errors="coerce"
)

df["price"] = pd.to_numeric(
    df["price"],
    errors="coerce"
)


# ==========================================
# CALCULATED SALES VALUE
# ==========================================

df["sales_value"] = df["quantity"] * df["price"]


# ==========================================
# SALES ANALYSIS
# ==========================================

print("\n" + "=" * 70)
print("                 SALES & ORDER ANALYSIS")
print("=" * 70)


# ------------------------------------------
# 1. TOTAL ORDERS
# ------------------------------------------

total_orders = df["order_id"].nunique()

print("\n🛒 1. TOTAL ORDERS")
print("-" * 70)

print(f"Total Orders: {total_orders}")


# ------------------------------------------
# 2. TOTAL UNITS SOLD
# ------------------------------------------

total_units = df["quantity"].sum()

print("\n📦 2. TOTAL UNITS SOLD")
print("-" * 70)

print(f"Total Units Sold: {int(total_units)}")


# ------------------------------------------
# 3. TOTAL REVENUE
# ------------------------------------------

total_revenue = df["total_amount"].sum()

print("\n💰 3. TOTAL REVENUE")
print("-" * 70)

print(f"Total Revenue: ${total_revenue:,.2f}")


# ------------------------------------------
# 4. AVERAGE ORDER VALUE
# ------------------------------------------

order_totals = (
    df.groupby("order_id")["total_amount"]
      .first()
)

average_order_value = order_totals.mean()

print("\n📊 4. AVERAGE ORDER VALUE")
print("-" * 70)

print(
    f"Average Order Value: "
    f"${average_order_value:,.2f}"
)


# ------------------------------------------
# 5. ORDER STATUS
# ------------------------------------------

print("\n📋 5. ORDER STATUS DISTRIBUTION")
print("-" * 70)

order_status = (
    df.groupby(
        ["order_id", "order_status"]
    )
    .size()
    .reset_index(name="items")
)

status_count = (
    order_status["order_status"]
    .value_counts()
)

print(status_count)


# ------------------------------------------
# 6. REVENUE BY CATEGORY
# ------------------------------------------

print("\n🏷️ 6. REVENUE BY CATEGORY")
print("-" * 70)

revenue_by_category = (
    df.groupby("category")["sales_value"]
      .sum()
      .sort_values(ascending=False)
)

print(
    revenue_by_category.round(2)
)


# ------------------------------------------
# 7. UNITS SOLD BY CATEGORY
# ------------------------------------------

print("\n📦 7. UNITS SOLD BY CATEGORY")
print("-" * 70)

units_by_category = (
    df.groupby("category")["quantity"]
      .sum()
      .sort_values(ascending=False)
)

print(units_by_category)


# ------------------------------------------
# 8. BEST-SELLING PRODUCTS
# ------------------------------------------

print("\n🏆 8. BEST-SELLING PRODUCTS")
print("-" * 70)

best_selling_products = (
    df.groupby(
        ["product_id", "title", "category"]
    )["quantity"]
    .sum()
    .reset_index(name="units_sold")
    .sort_values(
        "units_sold",
        ascending=False
    )
    .head(10)
)

print(
    best_selling_products.to_string(
        index=False
    )
)


# ------------------------------------------
# 9. TOP PRODUCTS BY REVENUE
# ------------------------------------------

print("\n💎 9. TOP PRODUCTS BY REVENUE")
print("-" * 70)

top_revenue_products = (
    df.groupby(
        ["product_id", "title", "category"]
    )["sales_value"]
    .sum()
    .reset_index(name="revenue")
    .sort_values(
        "revenue",
        ascending=False
    )
    .head(10)
)

print(
    top_revenue_products.to_string(
        index=False
    )
)


# ------------------------------------------
# 10. SALES BY DATE
# ------------------------------------------

print("\n📅 10. SALES BY DATE")
print("-" * 70)

sales_by_date = (
    df.groupby(
        df["order_date"].dt.date
    )["sales_value"]
    .sum()
    .sort_index()
)

print(sales_by_date.round(2))


# ------------------------------------------
# 11. SALES BY USER
# ------------------------------------------

print("\n👤 11. SALES BY USER")
print("-" * 70)

sales_by_user = (
    df.groupby("user_id")["total_amount"]
      .sum()
      .sort_values(ascending=False)
)

print(
    sales_by_user.round(2)
)


# ==========================================
# BUSINESS INSIGHTS
# ==========================================

print("\n" + "=" * 70)
print("                SALES BUSINESS INSIGHTS")
print("=" * 70)


# Highest revenue category

if not revenue_by_category.empty:

    top_revenue_category = (
        revenue_by_category.idxmax()
    )

    top_category_revenue = (
        revenue_by_category.max()
    )

    print(
        f"\n💰 Highest Revenue Category: "
        f"{top_revenue_category}"
    )

    print(
        f"   Revenue: "
        f"${top_category_revenue:,.2f}"
    )


# Best selling product

if not best_selling_products.empty:

    best_product = (
        best_selling_products.iloc[0]
    )

    print(
        f"\n🏆 Best-Selling Product: "
        f"{best_product['title']}"
    )

    print(
        f"   Units Sold: "
        f"{int(best_product['units_sold'])}"
    )


# Highest revenue product

if not top_revenue_products.empty:

    top_revenue_product = (
        top_revenue_products.iloc[0]
    )

    print(
        f"\n💎 Highest Revenue Product: "
        f"{top_revenue_product['title']}"
    )

    print(
        f"   Revenue: "
        f"${top_revenue_product['revenue']:,.2f}"
    )


# Confirmed orders

confirmed_orders = (
    order_status[
        order_status["order_status"]
        .str.lower()
        .eq("confirmed")
    ]["order_id"]
    .nunique()
)

cancelled_orders = (
    order_status[
        order_status["order_status"]
        .str.lower()
        .eq("cancelled")
    ]["order_id"]
    .nunique()
)

print(
    f"\n✅ Confirmed Orders: "
    f"{confirmed_orders}"
)

print(
    f"❌ Cancelled Orders: "
    f"{cancelled_orders}"
)


# Cancellation rate

if total_orders > 0:

    cancellation_rate = (
        cancelled_orders / total_orders
    ) * 100

    print(
        f"📉 Cancellation Rate: "
        f"{cancellation_rate:.2f}%"
    )


print("\n" + "=" * 70)
print("✅ SALES ANALYSIS COMPLETED")
print("=" * 70)