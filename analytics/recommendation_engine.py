import sys
import os
import mysql.connector

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

sys.path.append(
    os.path.dirname(
        os.path.dirname(
            os.path.abspath(__file__)
        )
    )
)

from config import DB_CONFIG
ACTIVITY_WEIGHTS = {
    "view": 1,
    "cart": 3,
    "purchase": 5
}


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


def get_user_preferences(user_id):

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            p.category,
            SUM(
                CASE ua.activity_type
                    WHEN 'view' THEN 1
                    WHEN 'cart' THEN 3
                    WHEN 'purchase' THEN 5
                    ELSE 0
                END
            ) AS activity_score
        FROM user_activity ua
        JOIN products p
            ON ua.product_id = p.product_id
        WHERE ua.user_id = %s
        GROUP BY p.category
        ORDER BY activity_score DESC
    """

    cursor.execute(query, (user_id,))
    preferences = cursor.fetchall()

    cursor.close()
    connection.close()

    return preferences

def get_similar_products(products, target_product_id):

    if not products:
        return []

    # Combine title + description
    product_texts = []

    for product in products:

        text = (
            str(product["title"]) + " " +
            str(product["description"] or "")
        )

        product_texts.append(text)

    # Convert text into TF-IDF vectors
    vectorizer = TfidfVectorizer(
        stop_words="english"
    )

    tfidf_matrix = vectorizer.fit_transform(product_texts)

    # Find target product
    target_index = None

    for index, product in enumerate(products):

        if product["product_id"] == target_product_id:
            target_index = index
            break

    if target_index is None:
        return []

    # Calculate similarity
    similarity_scores = cosine_similarity(
        tfidf_matrix[target_index],
        tfidf_matrix
    )[0]

    similar_products = []

    for index, product in enumerate(products):

        if product["product_id"] == target_product_id:
            continue

        similar_products.append({
            "product": product,
            "similarity": similarity_scores[index]
        })

    # Highest similarity first
    similar_products.sort(
        key=lambda x: x["similarity"],
        reverse=True
    )

    return similar_products

def get_user_top_product(user_id):

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            ua.product_id,
            p.title,
            p.category,
            SUM(
                CASE ua.activity_type
                    WHEN 'view' THEN 1
                    WHEN 'cart' THEN 3
                    WHEN 'purchase' THEN 5
                    ELSE 0
                END
            ) AS product_score
        FROM user_activity ua
        JOIN products p
            ON ua.product_id = p.product_id
        WHERE ua.user_id = %s
        GROUP BY
            ua.product_id,
            p.title,
            p.category
        ORDER BY product_score DESC
        LIMIT 1
    """

    cursor.execute(
        query,
        (user_id,)
    )

    top_product = cursor.fetchone()

    cursor.close()
    connection.close()

    return top_product

def get_user_interested_categories(user_id):

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            p.category,
            SUM(
                CASE ua.activity_type
                    WHEN 'view' THEN 1
                    WHEN 'cart' THEN 3
                    WHEN 'purchase' THEN 5
                    ELSE 0
                END
            ) AS activity_score
        FROM user_activity ua
        JOIN products p
            ON ua.product_id = p.product_id
        WHERE ua.user_id = %s
        GROUP BY p.category
        ORDER BY activity_score DESC
    """

    cursor.execute(query, (user_id,))

    categories = cursor.fetchall()

    cursor.close()
    connection.close()

    return categories

def get_recommendations(user_id, category=None):

    # Step 1: Get all categories the user is interested in
    interested_categories = get_user_interested_categories(user_id)

    if not interested_categories:
        return []

    # Use the top 3 interested categories
    interested_categories = interested_categories[:3]

    print("\n🎯 User Interested Categories")

    for item in interested_categories:
        print(
            f"{item['category']} → "
            f"{item['activity_score']} behavior score"
        )

    recommendations = []

    # Step 2: Process each interested category
    for category_data in interested_categories:

        target_category = category_data["category"]

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Get products from this category
        query = """
            SELECT
                p.product_id,
                p.title,
                p.category,
                p.price,
                p.rating,
                p.stock,
                p.description,
                p.image_url
            FROM products p
            WHERE p.category = %s
        """

        cursor.execute(
            query,
            (target_category,)
        )

        products = cursor.fetchall()

        cursor.close()
        connection.close()

        if not products:
            continue

        # Step 3: Find user's interacted products
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT DISTINCT product_id
            FROM user_activity
            WHERE user_id = %s
            """,
            (user_id,)
        )

        interacted_products = {
            row["product_id"]
            for row in cursor.fetchall()
        }

        cursor.close()
        connection.close()

        # Step 4: Score products
        for product in products:

            product_id = product["product_id"]

            # Skip products user already interacted with
            if product_id in interacted_products:
                continue

            # Rating score
            rating_score = (
                float(product["rating"]) / 5
            ) * 100

            # Category interest score
            category_score = min(
                float(category_data["activity_score"]),
                100
            )

            # Final recommendation score
            product["category_score"] = round(
                category_score
            )

            product["rating_score"] = round(
                rating_score
            )

            product["match_score"] = round(
                (rating_score * 0.6) +
                (category_score * 0.4)
            )

            recommendations.append(product)

    # Step 5: Sort by recommendation score
    recommendations.sort(
        key=lambda x: x["match_score"],
        reverse=True
    )

    # Step 6: Return top 5
    return recommendations[:5]

def main():

    user_id = 1

    preferences = get_user_preferences(user_id)

    print("\n📊 User Preferences\n")

    if not preferences:
        print("No user activity found.")
        return

    for item in preferences:
        print(
            f"{item['category']} → "
            f"{item['activity_score']} behavior score"
        )

    # Most interested category
    preferred_category = preferences[0]["category"]

    print(
        f"\n🎯 Most Interested Category: "
        f"{preferred_category}"
    )

    # Get recommendations
    recommendations = get_recommendations(
        user_id,
        preferred_category
    )

    print("\n🤖 Recommended Products\n")

    if not recommendations:
        print("No recommendations available.")
        return

    for product in recommendations:
        print(
            f"⭐ {product['title']} "
            f"| Rating: {product['rating']} "
            f"| Match Score: {product['match_score']}% "
            f"| Price: ${product['price']}"
        )

if __name__ == "__main__":
    main()