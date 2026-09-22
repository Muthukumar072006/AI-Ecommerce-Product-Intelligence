from flask import (
    Blueprint,
    request,
    redirect,
    url_for,
    session,
    render_template
)

import mysql.connector
from textblob import TextBlob

from config import DB_CONFIG


review = Blueprint("review", __name__)


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


@review.route("/review/add/<int:product_id>", methods=["POST"])
def add_review(product_id):

    # Check login
    if not session.get("user_id"):
        return redirect(url_for("auth.login"))

    user_id = session.get("user_id")

    # Get form data
    rating = request.form.get("rating")
    review_text = request.form.get(
        "review_text",
        ""
    ).strip()

    polarity = TextBlob(review_text).sentiment.polarity

    if polarity > 0:
        sentiment = "Positive"
    elif polarity < 0:
        sentiment = "Negative"
    else:
        sentiment = "Neutral"


    # =============================
    # RATING VALIDATION
    # =============================

    try:
        rating = int(rating)
    except (TypeError, ValueError):

        return render_template(
            "review_message.html",
            message="Please select a rating between 1 and 5.",
            message_type="error"
        ), 400


    if rating not in range(1, 6):

        return render_template(
            "review_message.html",
            message="Please select a rating between 1 and 5.",
            message_type="error"
        ), 400


    # =============================
    # REVIEW TEXT VALIDATION
    # =============================

    if not review_text:

        return render_template(
            "review_message.html",
            message="Review cannot be empty.",
            message_type="error"
        ), 400


    # =============================
    # DATABASE CONNECTION
    # =============================

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)


    try:

        # =============================
        # CHECK EXISTING REVIEW
        # =============================

        cursor.execute(
            """
            SELECT review_id
            FROM reviews
            WHERE user_id = %s
            AND product_id = %s
            """,
            (
                user_id,
                product_id
            )
        )

        existing_review = cursor.fetchone()


        if existing_review:

            return render_template(
                "review_message.html",
                message="You have already reviewed this product.",
                message_type="warning"
            ), 400


        # =============================
        # INSERT REVIEW
        # =============================

        cursor.execute(
    """
    INSERT INTO reviews
    (
        user_id,
        product_id,
        rating,
        review_text,
        sentiment
    )
    VALUES (%s, %s, %s, %s, %s)
    """,
    (
        user_id,
        product_id,
        rating,
        review_text,
        sentiment
    )
)

        connection.commit()


    finally:

        cursor.close()
        connection.close()


    # =============================
    # REDIRECT TO PRODUCT
    # =============================

    return redirect(
        url_for(
            "product_details",
            product_id=product_id
        )
    )