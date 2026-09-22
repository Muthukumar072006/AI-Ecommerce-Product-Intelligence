import sys
import os
import mysql.connector
import pandas as pd

from sklearn.ensemble import RandomForestRegressor


# Add project root to Python path
sys.path.append(
    os.path.dirname(
        os.path.dirname(
            os.path.abspath(__file__)
        )
    )
)

from config import DB_CONFIG


# ============================================
# DATABASE CONNECTION
# ============================================

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


# ============================================
# LOAD DEMAND HISTORY
# ============================================

def load_demand_data():

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            product_id,
            sale_date,
            quantity_sold
        FROM demand_history
        ORDER BY product_id, sale_date
    """

    cursor.execute(query)

    data = cursor.fetchall()

    cursor.close()
    connection.close()

    return pd.DataFrame(data)


# ============================================
# CREATE ML FEATURES
# ============================================

def create_features(df):

    df = df.copy()

    # Convert date
    df["sale_date"] = pd.to_datetime(
        df["sale_date"]
    )

    # Time features
    df["day"] = df["sale_date"].dt.day

    df["day_of_week"] = (
        df["sale_date"].dt.dayofweek
    )

    # Previous day demand
    df["lag_1"] = (
        df.groupby("product_id")["quantity_sold"]
        .shift(1)
    )

    # Previous 3-day demand
    df["lag_3"] = (
        df.groupby("product_id")["quantity_sold"]
        .shift(3)
    )

    # Previous 7-day demand
    df["lag_7"] = (
        df.groupby("product_id")["quantity_sold"]
        .shift(7)
    )

    # Remove rows without lag values
    df = df.dropna()

    return df


# ============================================
# TRAIN RANDOM FOREST MODEL
# ============================================

def train_model(df):

    features = [
        "product_id",
        "day",
        "day_of_week",
        "lag_1",
        "lag_3",
        "lag_7"
    ]

    X = df[features]
    y = df["quantity_sold"]

    model = RandomForestRegressor(
        n_estimators=100,
        random_state=42
    )

    model.fit(X, y)

    return model


# ============================================
# PREDICT NEXT DAY DEMAND
# ============================================

def predict_next_day_demand(model, df):

    predictions = []

    for product_id in df["product_id"].unique():

        product_data = df[
            df["product_id"] == product_id
        ].sort_values("sale_date")

        # Last available date
        last_date = product_data[
            "sale_date"
        ].max()

        # Previous demand values
        lag_1 = product_data[
            "quantity_sold"
        ].iloc[-1]

        lag_3 = product_data[
            "quantity_sold"
        ].iloc[-3]

        lag_7 = product_data[
            "quantity_sold"
        ].iloc[-7]

        # Next prediction date
        next_date = (
            last_date +
            pd.Timedelta(days=1)
        )

        # Features for prediction
        input_data = pd.DataFrame([{
            "product_id": int(product_id),
            "day": int(next_date.day),
            "day_of_week": int(
                next_date.dayofweek
            ),
            "lag_1": float(lag_1),
            "lag_3": float(lag_3),
            "lag_7": float(lag_7)
        }])

        predicted_demand = (
            model.predict(input_data)[0]
        )

        predictions.append({
            "product_id": int(product_id),
            "prediction_date": next_date.date(),
            "predicted_demand": int(
                round(
                    max(
                        predicted_demand,
                        0
                    )
                )
            )
        })

    return predictions


# ============================================
# PREDICT DEMAND FOR ONE PRODUCT
# ============================================

def predict_demand(product_id):

    df = load_demand_data()

    if df.empty:
        return None

    df = create_features(df)

    product_data = df[
        df["product_id"] == product_id
    ].sort_values("sale_date")

    if len(product_data) < 7:
        return None

    # Train model
    model = train_model(df)

    # Latest date
    last_date = product_data[
        "sale_date"
    ].max()

    # Previous demand values
    lag_1 = product_data[
        "quantity_sold"
    ].iloc[-1]

    lag_3 = product_data[
        "quantity_sold"
    ].iloc[-3]

    lag_7 = product_data[
        "quantity_sold"
    ].iloc[-7]

    # Next date
    next_date = (
        last_date +
        pd.Timedelta(days=1)
    )

    # Prediction input
    input_data = pd.DataFrame([{
        "product_id": int(product_id),
        "day": int(next_date.day),
        "day_of_week": int(
            next_date.dayofweek
        ),
        "lag_1": float(lag_1),
        "lag_3": float(lag_3),
        "lag_7": float(lag_7)
    }])

    prediction = model.predict(
        input_data
    )[0]

    return {
        "product_id": int(product_id),
        "prediction_date": next_date.date(),
        "predicted_demand": int(
            round(
                max(
                    prediction,
                    0
                )
            )
        )
    }


# ============================================
# SAVE PREDICTIONS TO DATABASE
# ============================================

def save_predictions(predictions):

    if not predictions:
        return

    connection = get_db_connection()
    cursor = connection.cursor()

    for prediction in predictions:

        cursor.execute(
            """
            INSERT INTO demand_predictions (
                product_id,
                prediction_date,
                predicted_demand
            )
            VALUES (%s, %s, %s)
            """,
            (
                int(
                    prediction["product_id"]
                ),
                prediction["prediction_date"],
                int(
                    prediction["predicted_demand"]
                )
            )
        )

    connection.commit()

    cursor.close()
    connection.close()

    print(
        "💾 Predictions saved to database!"
    )


# ============================================
# MAIN
# ============================================

def main():

    print(
        "\n📊 Loading Demand History..."
    )

    df = load_demand_data()

    print(
        f"Total records: {len(df)}"
    )

    if df.empty:

        print(
            "❌ No demand history found."
        )

        return

    print(
        "\n🤖 Creating ML Features..."
    )

    df = create_features(df)

    print(
        f"Training records: {len(df)}"
    )

    print(
        "\n🌲 Training Random Forest Model..."
    )

    model = train_model(df)

    print(
        "✅ Demand Prediction Model "
        "trained successfully!"
    )

    print(
        "\n🔮 Predicting Next Day Demand..."
    )

    predictions = predict_next_day_demand(
        model,
        df
    )

    print(
        "\n📈 Demand Predictions"
    )

    for prediction in predictions:

        print(
            f"Product ID: "
            f"{prediction['product_id']} "
            f"| Date: "
            f"{prediction['prediction_date']} "
            f"| Predicted Demand: "
            f"{prediction['predicted_demand']} "
            f"units"
        )

    save_predictions(
        predictions
    )


# ============================================
# RUN PROGRAM
# ============================================

if __name__ == "__main__":
    main()