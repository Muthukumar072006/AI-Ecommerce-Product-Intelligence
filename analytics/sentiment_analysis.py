import sys
import os
import mysql.connector
from textblob import TextBlob

sys.path.append(
    os.path.dirname(
        os.path.dirname(
            os.path.abspath(__file__)
        )
    )
)
from config import DB_CONFIG


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


def analyze_sentiment(text):

    polarity = TextBlob(text).sentiment.polarity

    if polarity > 0:
        return "Positive"

    elif polarity < 0:
        return "Negative"

    else:
        return "Neutral"


def main():

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT review_id, review_text
        FROM reviews
        WHERE review_text IS NOT NULL
    """)

    reviews = cursor.fetchall()

    for review in reviews:

        sentiment = analyze_sentiment(review["review_text"])

        cursor.execute("""
            UPDATE reviews
            SET sentiment = %s
            WHERE review_id = %s
        """, (
            sentiment,
            review["review_id"]
        ))

        print(
            f"Review {review['review_id']} → {sentiment}"
        )

    connection.commit()

    cursor.close()
    connection.close()

    print("\n✅ Sentiment analysis completed!")


if __name__ == "__main__":
    main()