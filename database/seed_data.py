import sys
import os
import requests
import mysql.connector

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import DB_CONFIG


API_URL = "https://dummyjson.com/products?limit=100"


def get_products():
    response = requests.get(API_URL)

    if response.status_code != 200:
        print("❌ Failed to fetch products")
        return []

    return response.json()["products"]


def insert_products(products):
    connection = mysql.connector.connect(**DB_CONFIG)
    cursor = connection.cursor()

    query = """
        INSERT INTO products
        (product_id, title, category, price, rating, stock, description, image_url)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            title = VALUES(title),
            category = VALUES(category),
            price = VALUES(price),
            rating = VALUES(rating),
            stock = VALUES(stock),
            description = VALUES(description),
            image_url = VALUES(image_url)
    """

    for product in products:
        values = (
            product["id"],
            product["title"],
            product["category"],
            product["price"],
            product["rating"],
            product["stock"],
            product["description"],
            product["thumbnail"]
        )

        cursor.execute(query, values)

    connection.commit()

    cursor.close()
    connection.close()

    print(f"✅ {len(products)} products inserted successfully!")


if __name__ == "__main__":
    products = get_products()

    if products:
        insert_products(products)