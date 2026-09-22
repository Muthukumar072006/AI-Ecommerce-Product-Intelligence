import os
import mysql.connector

from groq import Groq
from config import DB_CONFIG

def get_monthly_revenue():
    connection = mysql.connector.connect(**DB_CONFIG)
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            DATE_FORMAT(order_date, '%Y-%m') AS month,
            COALESCE(SUM(total_amount), 0) AS revenue
        FROM orders
        WHERE order_status = 'Confirmed'
        GROUP BY DATE_FORMAT(order_date, '%Y-%m')
        ORDER BY month
    """)

    monthly_revenue = cursor.fetchall()

    cursor.close()
    connection.close()

    return monthly_revenue

def predict_next_month_revenue(monthly_revenue):

    if not monthly_revenue:
        return 0

    revenues = [
        float(row["revenue"])
        for row in monthly_revenue
    ]

    if len(revenues) == 1:
        return revenues[0]

    growth_rates = []

    for i in range(1, len(revenues)):
        previous = revenues[i - 1]
        current = revenues[i]

        if previous > 0:
            growth = (current - previous) / previous
            growth_rates.append(growth)

    if not growth_rates:
        return revenues[-1]

    average_growth = sum(growth_rates) / len(growth_rates)

    predicted_revenue = revenues[-1] * (1 + average_growth)

    return round(predicted_revenue, 2)


def get_admin_data():
    connection = mysql.connector.connect(**DB_CONFIG)
    cursor = connection.cursor(dictionary=True)

    # Total users
    cursor.execute("""
        SELECT COUNT(*) AS total_users
        FROM users
        WHERE role = 'user'
    """)
    total_users = cursor.fetchone()["total_users"]

    # Total products
    cursor.execute("""
        SELECT COUNT(*) AS total_products
        FROM products
    """)
    total_products = cursor.fetchone()["total_products"]

    # Total orders
    cursor.execute("""
        SELECT COUNT(*) AS total_orders
        FROM orders
    """)
    total_orders = cursor.fetchone()["total_orders"]

    # Revenue
    cursor.execute("""
        SELECT COALESCE(SUM(total_amount), 0) AS total_revenue
        FROM orders
        WHERE order_status = 'Confirmed'
    """)
    total_revenue = cursor.fetchone()["total_revenue"]

    # Pending orders
    cursor.execute("""
        SELECT COUNT(*) AS pending_orders
        FROM orders
        WHERE order_status = 'Pending'
    """)
    pending_orders = cursor.fetchone()["pending_orders"]

    # Confirmed orders
    cursor.execute("""
        SELECT COUNT(*) AS confirmed_orders
        FROM orders
        WHERE order_status = 'Confirmed'
    """)
    confirmed_orders = cursor.fetchone()["confirmed_orders"]

    # Cancelled orders
    cursor.execute("""
        SELECT COUNT(*) AS cancelled_orders
        FROM orders
        WHERE order_status = 'Cancelled'
    """)
    cancelled_orders = cursor.fetchone()["cancelled_orders"]

    # Product categories
    cursor.execute("""
        SELECT category, COUNT(*) AS product_count
        FROM products
        GROUP BY category
        ORDER BY product_count DESC
    """)
    categories = cursor.fetchall()

    cursor.execute("""
        SELECT
            p.category,
            SUM(oi.quantity) AS units_sold,
            SUM(oi.quantity * oi.price) AS revenue
        FROM order_items oi
        JOIN products p
            ON oi.product_id = p.product_id
        JOIN orders o
            ON oi.order_id = o.order_id
        WHERE o.order_status = 'Confirmed'
        GROUP BY p.category
        ORDER BY revenue DESC
    """)

    category_sales = cursor.fetchall()

    cursor.close()
    connection.close()

    return {
        "total_users": total_users,
        "total_products": total_products,
        "total_orders": total_orders,
        "total_revenue": float(total_revenue or 0),
        "pending_orders": pending_orders,
        "confirmed_orders": confirmed_orders,
        "cancelled_orders": cancelled_orders,
        "categories": categories,
                "category_sales": category_sales
    }


def ask_admin_groq(question):

    admin_data = get_admin_data()
    monthly_revenue = get_monthly_revenue()
    predicted_revenue = predict_next_month_revenue(monthly_revenue)

    # ---------------------------------
    # Revenue Chart Data
    # ---------------------------------

    chart_labels = [
        row["month"]
        for row in monthly_revenue
    ]

    chart_values = [
        round(float(row["revenue"]) * 84, 2)
        for row in monthly_revenue
    ]

    if monthly_revenue:
        chart_labels.append("Next Month")
        chart_values.append(
            round(predicted_revenue * 84, 2)
        )

    # ---------------------------------
    # Decide whether chart is required
    # ---------------------------------

    question_lower = question.lower()

    revenue_keywords = [
        "revenue",
        "sales prediction",
        "predict revenue",
        "predict sales",
        "next month",
        "forecast",
        "future revenue",
        "revenue prediction",
        "sales forecast"
    ]

    show_chart = any(
        keyword in question_lower
        for keyword in revenue_keywords
    )

    # ---------------------------------
    # Groq Client
    # ---------------------------------

    client = Groq(
        api_key=os.environ.get("GROQ_API_KEY")
    )

    # ---------------------------------
    # AI System Prompt
    # ---------------------------------

    system_prompt = f"""
You are ShopAI Admin AI Assistant.

You help the administrator understand ecommerce
business performance using the database information
provided below.

ADMIN DATABASE DATA:

Total Users: {admin_data['total_users']}
Total Products: {admin_data['total_products']}
Total Orders: {admin_data['total_orders']}

Confirmed Revenue:
₹{admin_data['total_revenue'] * 84:.0f}

Pending Orders:
{admin_data['pending_orders']}

Confirmed Orders:
{admin_data['confirmed_orders']}

Cancelled Orders:
{admin_data['cancelled_orders']}

Category Data:
{admin_data['categories']}

Category Sales Data:
{admin_data['category_sales']}

Monthly Confirmed Revenue:
{monthly_revenue}

Next Month Revenue Prediction:
₹{predicted_revenue * 84:.0f}

RULES:

1. Use only the provided database information.
2. Do not invent numbers.
3. Answer admin business questions clearly.
4. Explain dashboard metrics when asked.
5. Keep answers concise and professional.
6. Use ₹ for revenue.
7. For business insight questions, use the provided
   sales data to explain the reason.
8. Mention relevant category revenue and units sold
   when available.
9. Do not claim demand unless the provided data
   supports a demand-related conclusion.
"""

    # ---------------------------------
    # Groq Request
    # ---------------------------------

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
        max_tokens=300
    )

    answer = response.choices[0].message.content

    # ---------------------------------
    # Return Response
    # ---------------------------------

    return {
        "answer": answer,
        "chart": {
            "type": "line",
            "labels": chart_labels,
            "values": chart_values
        } if show_chart else None
    }