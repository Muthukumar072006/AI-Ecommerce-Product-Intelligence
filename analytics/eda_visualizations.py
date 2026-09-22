import sys
import os

import pandas as pd
import numpy as np
import mysql.connector
import matplotlib.pyplot as plt


# ============================================================
# PROJECT ROOT PATH
# ============================================================

sys.path.append(
    os.path.dirname(
        os.path.dirname(
            os.path.abspath(__file__)
        )
    )
)

from config import DB_CONFIG


# ============================================================
# DATABASE CONNECTION
# ============================================================

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


# ============================================================
# LOAD SALES DATA
# ============================================================

def load_sales_data():

    connection = get_db_connection()

    query = """
        SELECT
            o.order_id,
            o.user_id,
            o.order_date,
            o.order_status,
            oi.product_id,
            oi.quantity,
            oi.price,
            p.title,
            p.category
        FROM orders o
        JOIN order_items oi
            ON o.order_id = oi.order_id
        JOIN products p
            ON oi.product_id = p.product_id
    """

    df = pd.read_sql(query, connection)

    connection.close()

    return df


# ============================================================
# LOAD DEMAND DATA
# ============================================================

def load_demand_data():

    connection = get_db_connection()

    query = """
        SELECT
            dh.product_id,
            p.title,
            p.category,
            dh.sale_date,
            dh.quantity_sold
        FROM demand_history dh
        JOIN products p
            ON dh.product_id = p.product_id
    """

    df = pd.read_sql(query, connection)

    connection.close()

    return df


# ============================================================
# LOAD CUSTOMER ACTIVITY
# ============================================================

def load_activity_data():

    connection = get_db_connection()

    query = """
        SELECT
            ua.user_id,
            ua.product_id,
            ua.activity_type,
            ua.activity_date,
            p.title,
            p.category
        FROM user_activity ua
        LEFT JOIN products p
            ON ua.product_id = p.product_id
    """

    df = pd.read_sql(query, connection)

    connection.close()

    return df


# ============================================================
# LOAD REVIEW DATA
# ============================================================

def load_review_data():

    connection = get_db_connection()

    query = """
        SELECT
            r.review_id,
            r.user_id,
            r.product_id,
            r.rating,
            r.review_text,
            r.sentiment,
            p.title,
            p.category
        FROM reviews r
        JOIN products p
            ON r.product_id = p.product_id
    """

    df = pd.read_sql(query, connection)

    connection.close()

    return df


# ============================================================
# MAIN VISUALIZATION
# ============================================================

def main():

    print("\n" + "=" * 60)
    print("📊 E-COMMERCE EDA VISUALIZATIONS")
    print("=" * 60)

    # Load datasets
    sales_df = load_sales_data()
    demand_df = load_demand_data()
    activity_df = load_activity_data()
    review_df = load_review_data()

    # ========================================================
    # DATA PREPARATION
    # ========================================================

    sales_df["order_date"] = pd.to_datetime(
        sales_df["order_date"],
        errors="coerce"
    )

    sales_df["quantity"] = pd.to_numeric(
        sales_df["quantity"],
        errors="coerce"
    )

    sales_df["price"] = pd.to_numeric(
        sales_df["price"],
        errors="coerce"
    )

    sales_df["sales_value"] = (
        sales_df["quantity"] *
        sales_df["price"]
    )

    demand_df["sale_date"] = pd.to_datetime(
        demand_df["sale_date"],
        errors="coerce"
    )

    demand_df["quantity_sold"] = pd.to_numeric(
        demand_df["quantity_sold"],
        errors="coerce"
    )

    review_df["rating"] = pd.to_numeric(
        review_df["rating"],
        errors="coerce"
    )


    # ========================================================
    # 1. SALES BY CATEGORY
    # ========================================================

    print("\n📊 Creating Sales by Category chart...")

    category_sales = (
        sales_df
        .groupby("category")["sales_value"]
        .sum()
        .sort_values(ascending=False)
    )

    plt.figure(figsize=(10, 6))

    category_sales.plot(
        kind="bar"
    )

    plt.title("Sales by Category")
    plt.xlabel("Category")
    plt.ylabel("Sales ($)")
    plt.xticks(rotation=45)
    plt.tight_layout()

    plt.show()


    # ========================================================
    # 2. TOP PRODUCTS BY DEMAND
    # ========================================================

    print("📦 Creating Top Products by Demand chart...")

    product_demand = (
        demand_df
        .groupby("title")["quantity_sold"]
        .sum()
        .sort_values(ascending=False)
        .head(5)
    )

    plt.figure(figsize=(10, 6))

    product_demand.plot(
        kind="bar"
    )

    plt.title("Top 5 Products by Demand")
    plt.xlabel("Product")
    plt.ylabel("Total Quantity Sold")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()

    plt.show()


    # ========================================================
    # 3. DAILY DEMAND TREND
    # ========================================================

    print("📈 Creating Daily Demand Trend chart...")

    daily_demand = (
        demand_df
        .groupby("sale_date")["quantity_sold"]
        .sum()
        .sort_index()
    )

    plt.figure(figsize=(12, 6))

    plt.plot(
        daily_demand.index,
        daily_demand.values,
        marker="o"
    )

    plt.title("Daily Demand Trend")
    plt.xlabel("Date")
    plt.ylabel("Quantity Sold")
    plt.xticks(rotation=45)
    plt.grid(True)
    plt.tight_layout()

    plt.show()


    # ========================================================
    # 4. CUSTOMER ACTIVITY
    # ========================================================

    print("👤 Creating Customer Activity chart...")

    activity_counts = (
        activity_df["activity_type"]
        .value_counts()
    )

    plt.figure(figsize=(8, 6))

    activity_counts.plot(
        kind="bar"
    )

    plt.title("Customer Activity")
    plt.xlabel("Activity Type")
    plt.ylabel("Number of Activities")
    plt.xticks(rotation=0)
    plt.tight_layout()

    plt.show()


    # ========================================================
    # 5. RATING DISTRIBUTION
    # ========================================================

    print("⭐ Creating Rating Distribution chart...")

    rating_counts = (
        review_df["rating"]
        .value_counts()
        .sort_index()
    )

    plt.figure(figsize=(8, 6))

    rating_counts.plot(
        kind="bar"
    )

    plt.title("Product Rating Distribution")
    plt.xlabel("Rating")
    plt.ylabel("Number of Reviews")
    plt.xticks(rotation=0)
    plt.tight_layout()

    plt.show()


    # ========================================================
    # 6. SENTIMENT DISTRIBUTION
    # ========================================================

    print("😊 Creating Sentiment Distribution chart...")

    sentiment_counts = (
        review_df["sentiment"]
        .value_counts()
    )

    plt.figure(figsize=(8, 6))

    sentiment_counts.plot(
        kind="bar"
    )

    plt.title("Review Sentiment Distribution")
    plt.xlabel("Sentiment")
    plt.ylabel("Number of Reviews")
    plt.xticks(rotation=0)
    plt.tight_layout()

    plt.show()


    # ========================================================
    # 7. PRODUCT-WISE DEMAND COMPARISON
    # ========================================================

    print("🔥 Creating Product Demand Comparison chart...")

    product_demand_all = (
        demand_df
        .groupby("title")["quantity_sold"]
        .sum()
        .sort_values(ascending=True)
    )

    plt.figure(figsize=(10, 6))

    product_demand_all.plot(
        kind="barh"
    )

    plt.title("Product-wise Total Demand")
    plt.xlabel("Total Demand")
    plt.ylabel("Product")
    plt.tight_layout()

    plt.show()


    # ========================================================
    # 8. PRODUCT DEMAND TREND
    # ========================================================

    print("📈 Creating Product Demand Trend chart...")

    selected_products = (
        demand_df["title"]
        .unique()
    )

    plt.figure(figsize=(12, 6))

    for product in selected_products:

        product_data = (
            demand_df[
                demand_df["title"] == product
            ]
            .groupby("sale_date")["quantity_sold"]
            .sum()
            .sort_index()
        )

        plt.plot(
            product_data.index,
            product_data.values,
            marker="o",
            label=product
        )

    plt.title("Product Demand Trends")
    plt.xlabel("Date")
    plt.ylabel("Quantity Sold")
    plt.xticks(rotation=45)
    plt.legend()
    plt.grid(True)
    plt.tight_layout()

    plt.show()


    # ========================================================
    # SUMMARY
    # ========================================================

    print("\n" + "=" * 60)
    print("✅ ALL EDA VISUALIZATIONS COMPLETED!")
    print("=" * 60)

    print("\n📌 Charts Created:")

    print("1. Sales by Category")
    print("2. Top 5 Products by Demand")
    print("3. Daily Demand Trend")
    print("4. Customer Activity")
    print("5. Product Rating Distribution")
    print("6. Review Sentiment Distribution")
    print("7. Product-wise Total Demand")
    print("8. Product Demand Trends")


# ============================================================
# RUN PROGRAM
# ============================================================

if __name__ == "__main__":
    main()