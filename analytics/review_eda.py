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
# LOAD REVIEW DATA
# ==========================================

connection = get_connection()

query = """
    SELECT
        r.review_id,
        r.user_id,
        r.product_id,
        r.rating,
        r.review_text,
        r.sentiment,
        r.review_date,
        p.title,
        p.category
    FROM reviews r
    LEFT JOIN products p
        ON r.product_id = p.product_id
"""

df = pd.read_sql(query, connection)

connection.close()


# ==========================================
# DATA PREPARATION
# ==========================================

df["rating"] = pd.to_numeric(
    df["rating"],
    errors="coerce"
)

df["review_date"] = pd.to_datetime(
    df["review_date"],
    errors="coerce"
)

df["sentiment"] = (
    df["sentiment"]
    .astype("string")
    .str.strip()
)


# ==========================================
# REVIEW EDA
# ==========================================

print("\n" + "=" * 70)
print("                 REVIEW EDA")
print("=" * 70)


# ------------------------------------------
# 1. TOTAL REVIEWS
# ------------------------------------------

print("\n📝 1. TOTAL REVIEWS")
print("-" * 70)

print(f"Total Reviews: {len(df)}")


# ------------------------------------------
# 2. AVERAGE RATING
# ------------------------------------------

print("\n⭐ 2. AVERAGE RATING")
print("-" * 70)

average_rating = df["rating"].mean()

print(f"Average Rating: {average_rating:.2f}")


# ------------------------------------------
# 3. RATING DISTRIBUTION
# ------------------------------------------

print("\n📊 3. RATING DISTRIBUTION")
print("-" * 70)

rating_distribution = (
    df["rating"]
    .value_counts()
    .sort_index()
)

print(rating_distribution)


# ------------------------------------------
# 4. SENTIMENT DISTRIBUTION
# ------------------------------------------

print("\n😊 4. SENTIMENT DISTRIBUTION")
print("-" * 70)

sentiment_distribution = (
    df["sentiment"]
    .value_counts()
)

print(sentiment_distribution)


# ------------------------------------------
# 5. SENTIMENT PERCENTAGE
# ------------------------------------------

print("\n📈 5. SENTIMENT PERCENTAGE")
print("-" * 70)

sentiment_percentage = (
    df["sentiment"]
    .value_counts(normalize=True)
    .mul(100)
    .round(2)
)

print(sentiment_percentage)


# ------------------------------------------
# 6. RATING BY CATEGORY
# ------------------------------------------

print("\n🏷️ 6. AVERAGE RATING BY CATEGORY")
print("-" * 70)

rating_by_category = (
    df.groupby("category")["rating"]
      .mean()
      .sort_values(ascending=False)
)

print(rating_by_category.round(2))


# ------------------------------------------
# 7. SENTIMENT BY CATEGORY
# ------------------------------------------

print("\n🎯 7. SENTIMENT BY CATEGORY")
print("-" * 70)

sentiment_by_category = pd.crosstab(
    df["category"],
    df["sentiment"]
)

print(sentiment_by_category)


# ------------------------------------------
# 8. PRODUCT REVIEW SUMMARY
# ------------------------------------------

print("\n🏆 8. PRODUCT REVIEW SUMMARY")
print("-" * 70)

product_summary = (
    df.groupby(
        ["product_id", "title", "category"]
    )
    .agg(
        review_count=("review_id", "count"),
        average_rating=("rating", "mean")
    )
    .reset_index()
    .sort_values(
        "average_rating",
        ascending=False
    )
)

product_summary["average_rating"] = (
    product_summary["average_rating"]
    .round(2)
)

print(
    product_summary.to_string(
        index=False
    )
)


# ------------------------------------------
# 9. NEGATIVE REVIEWS
# ------------------------------------------

print("\n😞 9. NEGATIVE REVIEWS")
print("-" * 70)

negative_reviews = df[
    df["sentiment"]
    .str.lower()
    .eq("negative")
]

if len(negative_reviews) > 0:

    print(
        negative_reviews[
            [
                "product_id",
                "title",
                "category",
                "rating",
                "review_text"
            ]
        ].to_string(index=False)
    )

else:
    print("No negative reviews found.")


# ------------------------------------------
# 10. POSITIVE REVIEWS
# ------------------------------------------

print("\n😊 10. POSITIVE REVIEWS")
print("-" * 70)

positive_reviews = df[
    df["sentiment"]
    .str.lower()
    .eq("positive")
]

print(
    f"Total Positive Reviews: "
    f"{len(positive_reviews)}"
)


# ==========================================
# BUSINESS INSIGHTS
# ==========================================

print("\n" + "=" * 70)
print("                REVIEW BUSINESS INSIGHTS")
print("=" * 70)


# Highest rated category

if not rating_by_category.empty:

    best_category = rating_by_category.idxmax()

    print(
        f"\n⭐ Highest Rated Category: "
        f"{best_category}"
    )

    print(
        f"   Average Rating: "
        f"{rating_by_category.max():.2f}"
    )


# Most common sentiment

if not sentiment_distribution.empty:

    common_sentiment = (
        sentiment_distribution.idxmax()
    )

    print(
        f"\n😊 Most Common Sentiment: "
        f"{common_sentiment}"
    )


# Most reviewed product

if not product_summary.empty:

    most_reviewed = (
        product_summary
        .sort_values(
            "review_count",
            ascending=False
        )
        .iloc[0]
    )

    print(
        f"\n📝 Most Reviewed Product: "
        f"{most_reviewed['title']}"
    )

    print(
        f"   Reviews: "
        f"{int(most_reviewed['review_count'])}"
    )


# Overall rating

print(
    f"\n⭐ Overall Average Rating: "
    f"{average_rating:.2f}"
)


print("\n" + "=" * 70)
print("✅ REVIEW EDA COMPLETED")
print("=" * 70)