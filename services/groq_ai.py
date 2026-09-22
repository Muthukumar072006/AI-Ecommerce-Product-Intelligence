import os
import mysql.connector

from dotenv import load_dotenv
from groq import Groq
from flask import session

from config import DB_CONFIG
from analytics.recommendation_engine import get_recommendations

load_dotenv()


# =========================================================
# GET PRODUCTS FROM DATABASE
# =========================================================

def get_products():

    connection = mysql.connector.connect(**DB_CONFIG)

    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            p.product_id,
            p.title,
            p.category,
            p.price,
            p.rating,
            p.stock,
            p.image_url,

            COUNT(r.review_id) AS total_reviews,

            COALESCE(
                SUM(
                    CASE
                        WHEN r.sentiment = 'Positive' THEN 1
                        ELSE 0
                    END
                ),
                0
            ) AS positive_reviews,

            COALESCE(
                SUM(
                    CASE
                        WHEN r.sentiment = 'Negative' THEN 1
                        ELSE 0
                    END
                ),
                0
            ) AS negative_reviews,

            COALESCE(
                SUM(
                    CASE
                        WHEN r.sentiment = 'Neutral' THEN 1
                        ELSE 0
                    END
                ),
                0
            ) AS neutral_reviews,

            COALESCE(
                MAX(dp.predicted_demand),
                0
            ) AS predicted_demand

        FROM products p

        LEFT JOIN reviews r
            ON p.product_id = r.product_id

        LEFT JOIN demand_predictions dp
            ON p.product_id = dp.product_id

        GROUP BY
            p.product_id,
            p.title,
            p.category,
            p.price,
            p.rating,
            p.stock,
            p.image_url

        ORDER BY p.rating DESC
    """

    cursor.execute(query)

    products = cursor.fetchall()

    cursor.close()
    connection.close()

    return products


# =========================================================
# FIND PRODUCTS MENTIONED BY AI
# =========================================================

def get_ai_product_cards(question, answer, products):
    question_lower = question.lower()

    # Category keywords
    category_keywords = {
        "laptops": ["laptop", "laptops", "macbook", "notebook", "computer"],
        "mobile-accessories": ["mobile accessory", "mobile accessories", "phone accessory"],
        "mens-watches": ["watch", "watches"],
        "mens-shirts": ["shirt", "shirts"],
        "mens-shoes": ["shoe", "shoes"],
        "beauty": ["beauty", "makeup", "mascara", "lipstick", "nail polish"],
        "fragrances": ["perfume", "fragrance"],
        "furniture": ["furniture", "sofa", "chair", "table"],
        "groceries": ["grocery", "groceries", "food"],
        "kitchen-accessories": ["kitchen", "stove", "kitchen accessories"]
    }

    detected_category = None

    for category, keywords in category_keywords.items():
        if any(keyword in question_lower for keyword in keywords):
            detected_category = category
            break

    matched_products = []

    # Category-based matching
    if detected_category:
        for product in products:
            if product["category"].lower() == detected_category:
                matched_products.append(product)

    # If no category detected, use title matching
    if not matched_products:
        answer_lower = answer.lower()

        for product in products:
            title = product["title"].lower()

            if title in answer_lower:
                matched_products.append(product)

    # Remove duplicates
    unique_products = []
    seen_ids = set()

    for product in matched_products:
        if product["product_id"] not in seen_ids:
            unique_products.append(product)
            seen_ids.add(product["product_id"])

    return [
        {
            "product_id": p["product_id"],
            "title": p["title"],
            "price": p["price"],
            "rating": p["rating"],
            "stock": p["stock"],
            "image_url": p["image_url"]
        }
        for p in unique_products[:5]
    ]


# =========================================================
# GET PERSONALIZED RECOMMENDATIONS
# =========================================================

def get_personalized_recommendations(user_id):

    connection = mysql.connector.connect(**DB_CONFIG)

    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            p.product_id,
            p.title,
            p.category,
            p.price,
            p.rating,

            SUM(
                CASE
                    WHEN ua.activity_type = 'view' THEN 1
                    WHEN ua.activity_type = 'cart' THEN 3
                    WHEN ua.activity_type = 'purchase' THEN 5
                    ELSE 0
                END
            ) AS behavior_score

        FROM user_activity ua

        JOIN products p
            ON ua.product_id = p.product_id

        WHERE ua.user_id = %s

        GROUP BY
            p.product_id,
            p.title,
            p.category,
            p.price,
            p.rating

        ORDER BY behavior_score DESC

        LIMIT 5
    """

    cursor.execute(
        query,
        (user_id,)
    )

    recommendations = cursor.fetchall()

    cursor.close()
    connection.close()

    return recommendations


# =========================================================
# ASK GROQ
# =========================================================

def ask_groq(question):

    user_id = session.get("user_id")

    personalized_recommendations = []

    if user_id:

        personalized_recommendations = get_recommendations(
            user_id
        )

    products = get_products()

    # -----------------------------------------------------
    # PRODUCT CONTEXT
    # -----------------------------------------------------

    product_context = "\n".join([

        f"""
Product ID: {p['product_id']}
Product: {p['title']}
Category: {p['category']}
Price: ${p['price']}
Rating: {p['rating']}
Stock: {p['stock']}
Total Reviews: {p['total_reviews']}
Positive Reviews: {p['positive_reviews']}
Negative Reviews: {p['negative_reviews']}
Neutral Reviews: {p['neutral_reviews']}
Predicted Demand: {p['predicted_demand']} units
"""

        for p in products

    ])


    # -----------------------------------------------------
    # PERSONALIZED RECOMMENDATION CONTEXT
    # -----------------------------------------------------

    recommendation_context = "\n".join([

        f"""
Product: {p['title']}
Category: {p['category']}
Price: ${p['price']}
Rating: {p['rating']}
Category Interest Score: {p['category_score']}
Rating Score: {p['rating_score']}
Match Score: {p['match_score']}
"""

        for p in personalized_recommendations

    ])


    # -----------------------------------------------------
    # GROQ CLIENT
    # -----------------------------------------------------

    client = Groq(
        api_key=os.environ.get(
            "GROQ_API_KEY"
        )
    )


    # -----------------------------------------------------
    # SYSTEM PROMPT
    # -----------------------------------------------------

    system_prompt = f"""
You are ShopAI, an intelligent AI shopping assistant
for an ecommerce website.

Your job is to help customers make better purchasing
decisions using the product information provided below.

IMPORTANT RULES:

1. Use ONLY the product database information provided below.

2. Do NOT invent products, prices, ratings, reviews,
   sentiment, stock or demand predictions.

3. When recommending products, use actual products
   from the database.

4. Consider price and rating when comparing products.

5. Consider customer review sentiment when discussing
   customer satisfaction.

6. Consider predicted demand when answering questions
   about future demand or product popularity.

7. If a product has no reviews, clearly say that there
   are no customer reviews available.

8. If predicted demand is 0, clearly mention that
   prediction data may not be available.

9. If the requested product or category does not exist,
   clearly tell the user.

10. Keep answers friendly, clear and concise.

11. Use bullet points when presenting multiple products.

12. Never make up information that is not present
    in the database.

13. When showing products, ALWAYS use the exact
    product names from the database.

14. Do NOT create fake product names.

PRODUCT DATABASE:

{product_context}


PERSONALIZED RECOMMENDATIONS FOR CURRENT USER:

{recommendation_context}


PERSONALIZATION RULE:

If the customer asks questions such as:

- What do you recommend for me?
- What should I buy?
- Recommend something for me
- Suggest products for me

use the PERSONALIZED RECOMMENDATIONS section.

These recommendations are based on the customer's
actual activity such as views, cart additions
and purchases.

Do not claim that a product is personalized if the
PERSONALIZED RECOMMENDATIONS section is empty.


ANSWER FORMAT:

When listing products, use a simple readable format.

Example:

Here are some laptops you may like:

• Apple MacBook Pro — $999.99 — ⭐ 4.99
• Huawei Matebook X Pro — $1399.99 — ⭐ 4.93

Do not create Markdown tables.

Answer the customer's question based on this database.
"""


    # -----------------------------------------------------
    # GROQ REQUEST
    # -----------------------------------------------------

    response = client.chat.completions.create(

        model="openai/gpt-oss-20b",

        messages=[

            {
                "role": "system",
                "content": system_prompt
            },

            {
                "role": "user",
                "content": question
            }

        ],

        temperature=0.3,

        max_tokens=250

    )


    answer = response.choices[0].message.content


    # -----------------------------------------------------
    # FIND ACTUAL PRODUCTS FOR FRONTEND
    # -----------------------------------------------------

    product_cards = get_ai_product_cards(
        question,
        answer,
        products
    )


    # -----------------------------------------------------
    # RETURN BOTH AI ANSWER + PRODUCT DATA
    # -----------------------------------------------------

    return {
        "answer": answer,
        "products": product_cards
    }