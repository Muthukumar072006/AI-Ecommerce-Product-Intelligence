import sys
import os
import mysql.connector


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
# PRODUCT-WISE SENTIMENT ANALYSIS
# ============================================

def get_product_sentiment():

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            p.product_id,
            p.title,

            COUNT(r.review_id) AS total_reviews,

            COALESCE(
                SUM(
                    CASE
                        WHEN r.sentiment = 'Positive'
                        THEN 1
                        ELSE 0
                    END
                ),
                0
            ) AS positive_reviews,

            COALESCE(
                SUM(
                    CASE
                        WHEN r.sentiment = 'Negative'
                        THEN 1
                        ELSE 0
                    END
                ),
                0
            ) AS negative_reviews,

            COALESCE(
                SUM(
                    CASE
                        WHEN r.sentiment = 'Neutral'
                        THEN 1
                        ELSE 0
                    END
                ),
                0
            ) AS neutral_reviews,

            CASE
                WHEN COUNT(r.review_id) = 0 THEN 0

                ELSE ROUND(
                    (
                        SUM(
                            CASE
                                WHEN r.sentiment = 'Positive'
                                THEN 1
                                ELSE 0
                            END
                        )
                        -
                        SUM(
                            CASE
                                WHEN r.sentiment = 'Negative'
                                THEN 1
                                ELSE 0
                            END
                        )
                    )
                    /
                    COUNT(r.review_id)
                    * 100,
                    2
                )
            END AS sentiment_score

        FROM products p

        LEFT JOIN reviews r
            ON p.product_id = r.product_id

        GROUP BY
            p.product_id,
            p.title

        ORDER BY
            sentiment_score DESC
    """

    cursor.execute(query)

    results = cursor.fetchall()

    cursor.close()
    connection.close()

    return results


# ============================================
# DISPLAY SENTIMENT REPORT
# ============================================

def main():

    print("\n📊 Product-wise Sentiment Analysis")

    results = get_product_sentiment()

    if not results:

        print("❌ No sentiment data found.")

        return

    for product in results:

        print(
            f"\n⭐ {product['title']}"
        )

        print(
            f"Total Reviews: "
            f"{product['total_reviews']}"
        )

        print(
            f"Positive: "
            f"{product['positive_reviews']}"
        )

        print(
            f"Negative: "
            f"{product['negative_reviews']}"
        )

        print(
            f"Neutral: "
            f"{product['neutral_reviews']}"
        )

        print(
            f"Sentiment Score: "
            f"{product['sentiment_score']}"
        )


# ============================================
# RUN
# ============================================

if __name__ == "__main__":
    main()