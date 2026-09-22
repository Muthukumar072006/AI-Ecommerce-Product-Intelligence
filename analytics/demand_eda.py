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


# ==============================
# DATABASE CONNECTION
# ==============================

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


# ==============================
# LOAD DEMAND HISTORY
# ==============================

def load_demand_history():

    connection = get_db_connection()

    query = """
        SELECT
            dh.history_id,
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


# ==============================
# LOAD DEMAND PREDICTIONS
# ==============================

def load_demand_predictions():

    connection = get_db_connection()

    query = """
        SELECT
            dp.prediction_id,
            dp.product_id,
            p.title,
            p.category,
            dp.prediction_date,
            dp.predicted_demand
        FROM demand_predictions dp
        JOIN products p
            ON dp.product_id = p.product_id
    """

    df = pd.read_sql(query, connection)

    connection.close()

    return df


# ==============================
# DATA PREPARATION
# ==============================

def prepare_data(df):

    df["sale_date"] = pd.to_datetime(
        df["sale_date"],
        errors="coerce"
    )

    df["quantity_sold"] = pd.to_numeric(
        df["quantity_sold"],
        errors="coerce"
    )

    return df


# ==============================
# MAIN EDA
# ==============================

def main():

    print("\n" + "=" * 60)
    print("📊 DEMAND ANALYSIS - EDA")
    print("=" * 60)

    # Load data
    demand_df = load_demand_history()
    prediction_df = load_demand_predictions()

    demand_df = prepare_data(demand_df)

    prediction_df["prediction_date"] = pd.to_datetime(
        prediction_df["prediction_date"],
        errors="coerce"
    )

    prediction_df["predicted_demand"] = pd.to_numeric(
        prediction_df["predicted_demand"],
        errors="coerce"
    )

    # ==============================
    # BASIC OVERVIEW
    # ==============================

    print("\n📌 Demand Dataset Overview")

    print(f"Total Records       : {len(demand_df)}")
    print(
        f"Unique Products     : "
        f"{demand_df['product_id'].nunique()}"
    )
    print(
        f"Unique Dates        : "
        f"{demand_df['sale_date'].nunique()}"
    )

    print(
        f"Total Quantity Sold : "
        f"{demand_df['quantity_sold'].sum()}"
    )

    print(
        f"Average Quantity    : "
        f"{demand_df['quantity_sold'].mean():.2f}"
    )


    # ==============================
    # PRODUCT-WISE DEMAND
    # ==============================

    print("\n" + "=" * 60)
    print("📦 PRODUCT-WISE DEMAND")
    print("=" * 60)

    product_demand = (
        demand_df
        .groupby(
            ["product_id", "title", "category"]
        )["quantity_sold"]
        .agg(
            total_demand="sum",
            average_demand="mean",
            maximum_demand="max"
        )
        .sort_values(
            "total_demand",
            ascending=False
        )
    )

    print(product_demand)


    # ==============================
    # TOP HIGH-DEMAND PRODUCTS
    # ==============================

    print("\n" + "=" * 60)
    print("🔥 TOP HIGH-DEMAND PRODUCTS")
    print("=" * 60)

    top_products = product_demand.head(5)

    for index, row in top_products.iterrows():

        print(
            f"⭐ {index[1]} | "
            f"Total Demand: {row['total_demand']:.0f} | "
            f"Average: {row['average_demand']:.2f}"
        )


    # ==============================
    # DAILY DEMAND
    # ==============================

    print("\n" + "=" * 60)
    print("📅 DAILY DEMAND")
    print("=" * 60)

    daily_demand = (
        demand_df
        .groupby("sale_date")["quantity_sold"]
        .sum()
        .sort_index()
    )

    print(daily_demand)


    # ==============================
    # PEAK DEMAND DATE
    # ==============================

    peak_date = daily_demand.idxmax()
    peak_quantity = daily_demand.max()

    print("\n📈 Peak Demand Date")

    print(
        f"Date     : {peak_date.date()}"
    )

    print(
        f"Quantity : {peak_quantity}"
    )


    # ==============================
    # AVERAGE DAILY DEMAND
    # ==============================

    average_daily_demand = daily_demand.mean()

    print("\n📊 Average Daily Demand")

    print(
        f"{average_daily_demand:.2f} units/day"
    )


    # ==============================
    # DEMAND TREND
    # ==============================

    print("\n" + "=" * 60)
    print("📈 DEMAND TREND")
    print("=" * 60)

    first_date = daily_demand.index.min()
    last_date = daily_demand.index.max()

    first_demand = daily_demand.loc[first_date]
    last_demand = daily_demand.loc[last_date]

    print(
        f"First Date Demand : {first_demand}"
    )

    print(
        f"Last Date Demand  : {last_demand}"
    )

    if last_demand > first_demand:

        print("Trend              : 📈 Increasing")

    elif last_demand < first_demand:

        print("Trend              : 📉 Decreasing")

    else:

        print("Trend              : ➡️ Stable")


    # ==============================
    # PRODUCT DEMAND TREND
    # ==============================

    print("\n" + "=" * 60)
    print("🔍 PRODUCT DEMAND TREND")
    print("=" * 60)

    product_trends = []

    for product_id, group in demand_df.groupby(
        "product_id"
    ):

        group = group.sort_values("sale_date")

        first_value = group.iloc[0]["quantity_sold"]
        last_value = group.iloc[-1]["quantity_sold"]

        if last_value > first_value:

            trend = "Increasing"

        elif last_value < first_value:

            trend = "Decreasing"

        else:

            trend = "Stable"

        product_trends.append({
            "product_id": product_id,
            "title": group.iloc[0]["title"],
            "trend": trend,
            "first_demand": first_value,
            "last_demand": last_value
        })

    trend_df = pd.DataFrame(product_trends)

    print(trend_df.to_string(index=False))


    # ==============================
    # DEMAND PREDICTIONS
    # ==============================

    print("\n" + "=" * 60)
    print("🤖 DEMAND PREDICTIONS")
    print("=" * 60)

    prediction_df = prediction_df.sort_values(
        "predicted_demand",
        ascending=False
    )

    for _, row in prediction_df.iterrows():

        print(
            f"⭐ {row['title']} | "
            f"Category: {row['category']} | "
            f"Predicted Demand: "
            f"{row['predicted_demand']:.0f}"
        )


    # ==============================
    # HIGHEST PREDICTED DEMAND
    # ==============================

    highest_prediction = prediction_df.iloc[0]

    print("\n🔮 Highest Predicted Demand")

    print(
        f"Product : {highest_prediction['title']}"
    )

    print(
        f"Demand  : "
        f"{highest_prediction['predicted_demand']:.0f}"
    )


    # ==============================
    # NUMPY STATISTICS
    # ==============================

    demand_values = demand_df[
        "quantity_sold"
    ].dropna().to_numpy()

    print("\n" + "=" * 60)
    print("🧮 NUMPY DEMAND STATISTICS")
    print("=" * 60)

    print(
        f"Minimum Demand : "
        f"{np.min(demand_values)}"
    )

    print(
        f"Maximum Demand : "
        f"{np.max(demand_values)}"
    )

    print(
        f"Median Demand  : "
        f"{np.median(demand_values):.2f}"
    )

    print(
        f"Std Deviation  : "
        f"{np.std(demand_values):.2f}"
    )


    # ==============================
    # BUSINESS INSIGHTS
    # ==============================

    print("\n" + "=" * 60)
    print("💡 BUSINESS INSIGHTS")
    print("=" * 60)

    highest_demand_product = product_demand.iloc[0]

    print(
        f"1️⃣ Highest Demand Product : "
        f"{product_demand.index[0][1]}"
    )

    print(
        f"   Total Demand           : "
        f"{highest_demand_product['total_demand']:.0f}"
    )

    print(
        f"2️⃣ Average Daily Demand   : "
        f"{average_daily_demand:.2f} units"
    )

    print(
        f"3️⃣ Peak Demand Date       : "
        f"{peak_date.date()}"
    )

    print(
        f"4️⃣ Peak Demand Quantity   : "
        f"{peak_quantity} units"
    )

    print(
        f"5️⃣ Highest Predicted Product : "
        f"{highest_prediction['title']}"
    )

    print(
        f"   Predicted Demand          : "
        f"{highest_prediction['predicted_demand']:.0f}"
    )

    print(
        f"6️⃣ Overall Demand Trend   : "
        f"{'Increasing' if last_demand > first_demand else 'Decreasing' if last_demand < first_demand else 'Stable'}"
    )

    print("\n" + "=" * 60)
    print("✅ Demand EDA Completed Successfully!")
    print("=" * 60)


# ==============================
# RUN
# ==============================

if __name__ == "__main__":
    main()