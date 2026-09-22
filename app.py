from flask import Flask, render_template, session,request
from routes.admin_routes import admin
from flask import Flask, render_template, session, redirect, url_for
import mysql.connector

from config import DB_CONFIG
from routes.auth_routes import auth
from routes.cart_routes import cart
from routes.review_routes import review

from analytics.recommendation_engine import (
    get_user_preferences,
    get_recommendations
)

from ml.demand_model import predict_demand

from services.groq_ai import ask_groq

app = Flask(__name__)

# Secret key for session
app.secret_key = "shopai-secret-key"


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


# =========================
# REGISTER AUTH ROUTES
# =========================

app.register_blueprint(auth)
app.register_blueprint(cart)
app.register_blueprint(review)
app.register_blueprint(admin)

# =========================
# HOME
# =========================

@app.route("/")
def home():

    recommendations = []
    preferred_category = None

    if session.get("user_id"):

        user_id = session.get("user_id")

        preferences = get_user_preferences(user_id)

        if preferences:

            preferred_category = preferences[0]["category"]

            recommendations = get_recommendations(
                user_id,
                preferred_category
            )

    return render_template(
        "index.html",
        recommendations=recommendations,
        preferred_category=preferred_category
    )


# =========================
# PRODUCTS
# =========================

@app.route("/products")
def products():

    category = request.args.get("category")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if category:

        cursor.execute(
            """
            SELECT *
            FROM products
            WHERE category = %s
            ORDER BY title
            """,
            (category,)
        )

    else:

        cursor.execute(
            """
            SELECT *
            FROM products
            ORDER BY title
            """
        )

    products = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "products.html",
        products=products,
        selected_category=category
    )

@app.route("/categories")
def categories():

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            category,
            COUNT(*) AS product_count
        FROM products
        GROUP BY category
        ORDER BY category
    """)

    categories = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "categories.html",
        categories=categories
    )

@app.route("/recommendations")
def recommendations():

    if not session.get("user_id"):
        return redirect(url_for("auth.login"))

    user_id = session.get("user_id")

    preferences = get_user_preferences(user_id)

    recommended_products = []
    preferred_category = None

    if preferences:

        preferred_category = preferences[0]["category"]

        recommended_products = get_recommendations(
            user_id,
            preferred_category
        )

    return render_template(
        "recommendations.html",
        recommendations=recommended_products,
        preferred_category=preferred_category
    )

# =========================
# PRODUCT DETAILS
# =========================

@app.route("/product/<int:product_id>")
def product_details(product_id):

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # Get product
    cursor.execute(
        """
        SELECT *
        FROM products
        WHERE product_id = %s
        """,
        (product_id,)
    )

    product = cursor.fetchone()

    if product is None:
        cursor.close()
        connection.close()
        return "Product not found", 404

    # Track product view
    if session.get("user_id"):

        activity_query = """
            INSERT INTO user_activity
            (user_id, product_id, activity_type)
            VALUES (%s, %s, %s)
        """

        cursor.execute(
            activity_query,
            (
                session.get("user_id"),
                product_id,
                "view"
            )
        )

        connection.commit()

    # Get reviews
    review_query = """
        SELECT
            reviews.review_id,
            reviews.rating,
            reviews.review_text,
            reviews.review_date,
            users.name
        FROM reviews
        JOIN users
            ON reviews.user_id = users.user_id
        WHERE reviews.product_id = %s
        ORDER BY reviews.review_date DESC
    """

    cursor.execute(review_query, (product_id,))

    reviews = cursor.fetchall()

    cursor.close()
    connection.close()

    predicted_demand = predict_demand(product_id)

    return render_template(
        "product_details.html",
        product=product,
        reviews=reviews,
        predicted_demand=predicted_demand
    )

@app.route("/ai-assistant", methods=["POST"])
def ai_assistant():

    from flask import request, jsonify

    data = request.get_json()

    question = data.get("question", "").strip()

    if not question:
        return jsonify({
            "success": False,
            "message": "Please enter a question."
        }), 400

    try:

        ai_result = ask_groq(question)

        return jsonify({
            "success": True,
            "answer": ai_result["answer"],
            "products": ai_result["products"]
        })

    except Exception as e:

        print("Groq Error:", e)

        return jsonify({
            "success": False,
            "message": "AI Assistant is temporarily unavailable."
        }), 500


@app.route("/admin-ai-assistant", methods=["POST"])
def admin_ai_assistant():

    from flask import request, jsonify, session
    from services.admin_ai import ask_admin_groq

    # Admin access check
    if session.get("role") != "admin":
        return jsonify({
            "success": False,
            "message": "Admin access required."
        }), 403

    data = request.get_json()

    question = data.get("question", "").strip()

    if not question:
        return jsonify({
            "success": False,
            "message": "Please enter a question."
        }), 400

    try:

        ai_result = ask_admin_groq(question)

        return jsonify({
            "success": True,
            "answer": ai_result["answer"],
            "chart": ai_result.get("chart")
        })

    except Exception as e:

        print("Admin Groq Error:", e)

        return jsonify({
            "success": False,
            "message": "Admin AI Assistant is temporarily unavailable."
        }), 500


if __name__ == "__main__":
    app.run(debug=True)