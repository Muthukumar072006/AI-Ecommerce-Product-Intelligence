from flask import Blueprint, render_template, redirect, url_for, session,request
import mysql.connector

from config import DB_CONFIG


admin = Blueprint("admin", __name__)


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


# =========================
# ADMIN ACCESS CHECK
# =========================

def admin_required():

    if not session.get("user_id"):
        return redirect(url_for("auth.login"))

    if session.get("role") != "admin":
        return redirect(url_for("home"))

    return None


# =========================
# ADMIN DASHBOARD
# =========================

@admin.route("/admin")
def dashboard():

    access = admin_required()

    if access:
        return access

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # Total Users
    cursor.execute("""
        SELECT COUNT(*) AS total_users
        FROM users
        WHERE role = 'user'
    """)

    total_users = cursor.fetchone()["total_users"]

    # Total Products
    cursor.execute("""
        SELECT COUNT(*) AS total_products
        FROM products
    """)

    total_products = cursor.fetchone()["total_products"]

    # Total Orders
    cursor.execute("""
        SELECT COUNT(*) AS total_orders
        FROM orders
    """)

    total_orders = cursor.fetchone()["total_orders"]

    # Total Revenue
    cursor.execute("""
        SELECT COALESCE(SUM(total_amount), 0) AS total_revenue
        FROM orders
        WHERE order_status = 'Confirmed'
    """)

    total_revenue = cursor.fetchone()["total_revenue"]

    cursor.execute("""
    SELECT COUNT(*) AS pending_orders
    FROM orders
    WHERE order_status = 'Pending'
    """)
    pending_orders = cursor.fetchone()["pending_orders"]


    cursor.execute("""
    SELECT COUNT(*) AS confirmed_orders
    FROM orders
    WHERE order_status = 'Confirmed'
    """)
    confirmed_orders = cursor.fetchone()["confirmed_orders"]


    cursor.execute("""
    SELECT COUNT(*) AS cancelled_orders
    FROM orders
    WHERE order_status = 'Cancelled'
    """)
    cancelled_orders = cursor.fetchone()["cancelled_orders"]

    # Products by Category
    cursor.execute("""
    SELECT
        category,
        COUNT(*) AS product_count
    FROM products
    GROUP BY category
    ORDER BY product_count DESC
    """)

    category_data = cursor.fetchall()

    # Revenue by Category
    cursor.execute("""
    SELECT
        p.category,
        COALESCE(SUM(oi.quantity * oi.price), 0) AS revenue
    FROM order_items oi
    JOIN products p
        ON oi.product_id = p.product_id
    JOIN orders o
        ON oi.order_id = o.order_id
    WHERE o.order_status = 'Confirmed'
    GROUP BY p.category
    ORDER BY revenue DESC
    """)

    revenue_category_data = cursor.fetchall()

    # Top Selling Products
    cursor.execute("""
    SELECT
        p.product_id,
        p.title,
        SUM(oi.quantity) AS units_sold,
        SUM(oi.quantity * oi.price) AS revenue
    FROM order_items oi
    JOIN products p
        ON oi.product_id = p.product_id
    JOIN orders o
        ON oi.order_id = o.order_id
    WHERE o.order_status = 'Confirmed'
    GROUP BY p.product_id, p.title
    ORDER BY units_sold DESC
    LIMIT 5
    """)

    top_products = cursor.fetchall()

    # Recent Orders
    cursor.execute("""
    SELECT
        o.order_id,
        o.full_name,
        o.total_amount,
        o.order_status
    FROM orders o
    ORDER BY o.order_id DESC
    LIMIT 5
    """)

    recent_orders = cursor.fetchall()
   
    cursor.close()
    connection.close()

    return render_template(
    "admin/dashboard.html",
    total_users=total_users,
    total_products=total_products,
    total_orders=total_orders,
    total_revenue=total_revenue,
    pending_orders=pending_orders,
    confirmed_orders=confirmed_orders,
    cancelled_orders=cancelled_orders,
    category_data=category_data,
    revenue_category_data=revenue_category_data,
    top_products=top_products,
    recent_orders=recent_orders
    )

# =========================
# ADMIN PRODUCTS
# =========================

@admin.route("/admin/products")
def products():

    access = admin_required()

    if access:
        return access

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            product_id,
            title,
            category,
            price,
            rating,
            stock,
            description,
            image_url
        FROM products
        ORDER BY product_id DESC
    """)

    products = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "admin/products.html",
        products=products
    )

# =========================
# ADD PRODUCT
# =========================

@admin.route("/admin/products/add", methods=["GET", "POST"])
def add_product():

    access = admin_required()

    if access:
        return access

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()
        price = request.form.get("price", "0")
        rating = request.form.get("rating", "0")
        stock = request.form.get("stock", "0")
        description = request.form.get("description", "").strip()
        image_url = request.form.get("image_url", "").strip()

        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO products
            (
                title,
                category,
                price,
                rating,
                stock,
                description,
                image_url
            )
            VALUES
            (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                title,
                category,
                price,
                rating,
                stock,
                description,
                image_url
            )
        )

        connection.commit()

        cursor.close()
        connection.close()

        return redirect(url_for("admin.products"))

    return render_template(
        "admin/add_product.html"
    )

# =========================
# EDIT PRODUCT
# =========================

@admin.route("/admin/products/edit/<int:product_id>", methods=["GET", "POST"])
def edit_product(product_id):

    access = admin_required()

    if access:
        return access

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # Get product
    cursor.execute(
        """
        SELECT
            product_id,
            title,
            category,
            price,
            rating,
            stock,
            description,
            image_url
        FROM products
        WHERE product_id = %s
        """,
        (product_id,)
    )

    product = cursor.fetchone()

    # Product not found
    if not product:
        cursor.close()
        connection.close()
        return redirect(url_for("admin.products"))

    # Update product
    if request.method == "POST":

        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()
        price = request.form.get("price", "0")
        rating = request.form.get("rating", "0")
        stock = request.form.get("stock", "0")
        description = request.form.get("description", "").strip()
        image_url = request.form.get("image_url", "").strip()

        cursor.execute(
            """
            UPDATE products
            SET
                title = %s,
                category = %s,
                price = %s,
                rating = %s,
                stock = %s,
                description = %s,
                image_url = %s
            WHERE product_id = %s
            """,
            (
                title,
                category,
                price,
                rating,
                stock,
                description,
                image_url,
                product_id
            )
        )

        connection.commit()

        cursor.close()
        connection.close()

        return redirect(url_for("admin.products"))

    cursor.close()
    connection.close()

    return render_template(
        "admin/edit_product.html",
        product=product
    )

# =========================
# DELETE PRODUCT
# =========================

@admin.route("/admin/products/delete/<int:product_id>", methods=["POST"])
def delete_product(product_id):
    access = admin_required()
    if access:
        return access

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # Check whether product exists
    cursor.execute(
        """
        SELECT product_id, title
        FROM products
        WHERE product_id = %s
        """,
        (product_id,)
    )

    product = cursor.fetchone()

    if not product:
        cursor.close()
        connection.close()
        return redirect(url_for("admin.products"))

    # Check related records
    related_tables = [
        "order_items",
        "user_activity",
        "cart_items",
        "reviews",
        "demand_history",
        "demand_predictions"
    ]

    for table in related_tables:
        cursor.execute(
            f"""
            SELECT COUNT(*) AS count
            FROM {table}
            WHERE product_id = %s
            """,
            (product_id,)
        )

        result = cursor.fetchone()

        if result["count"] > 0:
            cursor.close()
            connection.close()

            return redirect(url_for("admin.products"))

    # Delete product only if no related records exist
    cursor.execute(
        """
        DELETE FROM products
        WHERE product_id = %s
        """,
        (product_id,)
    )

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for("admin.products"))

# =========================
# ADMIN ORDERS
# =========================

@admin.route("/admin/orders")
def orders():
    access = admin_required()
    if access:
        return access

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            o.order_id,
            o.user_id,
            o.full_name,
            o.phone,
            o.email,
            o.address,
            o.city,
            o.state,
            o.pincode,
            o.total_amount,
            o.order_status,
            o.order_date
        FROM orders o
        ORDER BY o.order_id DESC
    """)

    orders = cursor.fetchall()

    # Get products for each order
    for order in orders:
        cursor.execute("""
            SELECT
                oi.product_id,
                oi.quantity,
                oi.price,
                p.title,
                p.image_url
            FROM order_items oi
            JOIN products p
                ON oi.product_id = p.product_id
            WHERE oi.order_id = %s
        """, (order["order_id"],))

        order["items"] = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "admin/orders.html",
        orders=orders
    )

# =========================
# UPDATE ORDER STATUS
# =========================

@admin.route("/admin/orders/update-status/<int:order_id>", methods=["POST"])
def update_order_status(order_id):
    access = admin_required()
    if access:
        return access

    status = request.form.get("order_status", "").strip()

    allowed_statuses = [
        "Pending",
        "Confirmed",
        "Cancelled"
    ]

    if status not in allowed_statuses:
        return redirect(url_for("admin.orders"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        UPDATE orders
        SET order_status = %s
        WHERE order_id = %s
        """,
        (status, order_id)
    )

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for("admin.orders"))

# =========================
# ADMIN USERS
# =========================

@admin.route("/admin/users")
def users():
    access = admin_required()
    if access:
        return access

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            user_id,
            name,
            email,
            role
        FROM users
        ORDER BY user_id DESC
    """)

    users = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "admin/users.html",
        users=users
    )

@admin.route("/admin/categories")
def categories():
    access = admin_required()

    if access:
        return access

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            category,
            COUNT(*) AS product_count
        FROM products
        GROUP BY category
        ORDER BY product_count DESC
    """)

    categories = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "admin/categories.html",
        categories=categories
    )