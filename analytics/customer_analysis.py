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
# LOAD USER ACTIVITY DATA
# ==========================================

connection = get_connection()

query = """
    SELECT
        ua.activity_id,
        ua.user_id,
        ua.product_id,
        ua.activity_type,
        ua.activity_date,
        p.title,
        p.category,
        p.price,
        p.rating
    FROM user_activity ua
    LEFT JOIN products p
        ON ua.product_id = p.product_id
"""

df = pd.read_sql(query, connection)

connection.close()


# ==========================================
# DATA PREPARATION
# ==========================================

df["activity_date"] = pd.to_datetime(
    df["activity_date"],
    errors="coerce"
)

df["price"] = pd.to_numeric(
    df["price"],
    errors="coerce"
)

df["rating"] = pd.to_numeric(
    df["rating"],
    errors="coerce"
)


# ==========================================
# CUSTOMER ANALYSIS
# ==========================================

print("\n" + "=" * 70)
print("          CUSTOMER & USER BEHAVIOR ANALYSIS")
print("=" * 70)


# ------------------------------------------
# 1. TOTAL USERS
# ------------------------------------------

total_users = df["user_id"].nunique()

print("\n👤 1. ACTIVE USERS")
print("-" * 70)

print(f"Total Active Users: {total_users}")


# ------------------------------------------
# 2. TOTAL ACTIVITIES
# ------------------------------------------

total_activities = len(df)

print("\n📊 2. TOTAL USER ACTIVITIES")
print("-" * 70)

print(f"Total Activities: {total_activities}")


# ------------------------------------------
# 3. ACTIVITY TYPE DISTRIBUTION
# ------------------------------------------

print("\n🔄 3. ACTIVITY TYPE DISTRIBUTION")
print("-" * 70)

activity_distribution = (
    df["activity_type"]
    .value_counts()
)

print(activity_distribution)


# ------------------------------------------
# 4. ACTIVITY PERCENTAGE
# ------------------------------------------

print("\n📈 4. ACTIVITY PERCENTAGE")
print("-" * 70)

activity_percentage = (
    df["activity_type"]
    .value_counts(normalize=True)
    .mul(100)
    .round(2)
)

print(activity_percentage)


# ------------------------------------------
# 5. MOST INTERACTED PRODUCTS
# ------------------------------------------

print("\n🔥 5. MOST INTERACTED PRODUCTS")
print("-" * 70)

popular_products = (
    df[df["product_id"].notna()]
    .groupby(
        ["product_id", "title", "category"]
    )
    .size()
    .reset_index(name="interaction_count")
    .sort_values(
        "interaction_count",
        ascending=False
    )
    .head(10)
)

print(
    popular_products.to_string(
        index=False
    )
)


# ------------------------------------------
# 6. MOST INTERESTED CATEGORIES
# ------------------------------------------

print("\n🏷️ 6. MOST INTERESTED CATEGORIES")
print("-" * 70)

category_interest = (
    df[df["category"].notna()]
    .groupby("category")
    .size()
    .sort_values(
        ascending=False
    )
)

print(category_interest)


# ------------------------------------------
# 7. CATEGORY INTEREST PERCENTAGE
# ------------------------------------------

print("\n📊 7. CATEGORY INTEREST PERCENTAGE")
print("-" * 70)

category_percentage = (
    df[df["category"].notna()]
    ["category"]
    .value_counts(normalize=True)
    .mul(100)
    .round(2)
)

print(category_percentage)


# ------------------------------------------
# 8. USER ACTIVITY SUMMARY
# ------------------------------------------

print("\n👤 8. USER ACTIVITY SUMMARY")
print("-" * 70)

user_activity = (
    df.groupby("user_id")
      .size()
      .reset_index(
          name="activity_count"
      )
      .sort_values(
          "activity_count",
          ascending=False
      )
)

print(
    user_activity.to_string(
        index=False
    )
)


# ------------------------------------------
# 9. MOST VIEWED PRODUCTS
# ------------------------------------------

print("\n👀 9. MOST VIEWED PRODUCTS")
print("-" * 70)

most_viewed = (
    df[
        df["activity_type"]
        .str.lower()
        .eq("view")
    ]
    .groupby(
        ["product_id", "title", "category"]
    )
    .size()
    .reset_index(
        name="view_count"
    )
    .sort_values(
        "view_count",
        ascending=False
    )
    .head(10)
)

if len(most_viewed) > 0:
    print(
        most_viewed.to_string(
            index=False
        )
    )
else:
    print("No view activity found.")


# ------------------------------------------
# 10. PURCHASE ACTIVITY
# ------------------------------------------

print("\n🛒 10. PURCHASE ACTIVITY")
print("-" * 70)

purchase_activity = (
    df[
        df["activity_type"]
        .str.lower()
        .eq("purchase")
    ]
)

print(
    f"Total Purchase Activities: "
    f"{len(purchase_activity)}"
)

if len(purchase_activity) > 0:

    purchase_products = (
        purchase_activity
        .groupby(
            ["product_id", "title", "category"]
        )
        .size()
        .reset_index(
            name="purchase_count"
        )
        .sort_values(
            "purchase_count",
            ascending=False
        )
    )

    print("\nPurchased Products:")

    print(
        purchase_products.to_string(
            index=False
        )
    )


# ------------------------------------------
# 11. CART ACTIVITY
# ------------------------------------------

print("\n🛒 11. CART ACTIVITY")
print("-" * 70)

cart_activity = (
    df[
        df["activity_type"]
        .str.lower()
        .eq("cart")
    ]
)

print(
    f"Total Cart Activities: "
    f"{len(cart_activity)}"
)


# ==========================================
# BUSINESS INSIGHTS
# ==========================================

print("\n" + "=" * 70)
print("              CUSTOMER BUSINESS INSIGHTS")
print("=" * 70)


# Most common activity

if not activity_distribution.empty:

    top_activity = activity_distribution.idxmax()

    print(
        f"\n🔹 Most Common Activity: "
        f"{top_activity}"
    )


# Most interested category

if not category_interest.empty:

    top_category = category_interest.idxmax()

    print(
        f"🔹 Most Interested Category: "
        f"{top_category}"
    )


# Most interacted product

if not popular_products.empty:

    top_product = popular_products.iloc[0]

    print(
        f"🔹 Most Interacted Product: "
        f"{top_product['title']}"
    )

    print(
        f"   Category: {top_product['category']}"
    )

    print(
        f"   Interactions: "
        f"{top_product['interaction_count']}"
    )


# Average activities per user

if total_users > 0:

    avg_activity_per_user = (
        total_activities / total_users
    )

    print(
        f"🔹 Average Activities per User: "
        f"{avg_activity_per_user:.2f}"
    )


print("\n" + "=" * 70)
print("✅ CUSTOMER ANALYSIS COMPLETED")
print("=" * 70)