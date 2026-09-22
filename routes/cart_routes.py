from flask import Blueprint, redirect, url_for, session, render_template, request
import mysql.connector

from config import DB_CONFIG

cart = Blueprint("cart", __name__)


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


@cart.route("/cart/add/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):

    if not session.get("user_id"):
        return redirect(url_for("auth.login"))

    user_id = session.get("user_id")

    connection = get_db_connection()
    cursor = connection.cursor()

    query = """
        INSERT INTO cart_items
        (user_id, product_id, quantity)
        VALUES (%s, %s, 1)
        ON DUPLICATE KEY UPDATE
        quantity = quantity + 1
    """

    cursor.execute(query, (user_id, product_id))

    activity_query = """
        INSERT INTO user_activity
        (user_id, product_id, activity_type)
        VALUES (%s, %s, %s)
    """

    cursor.execute(
        activity_query,
        (user_id, product_id, "cart")
    )

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for("cart.view_cart"))

@cart.route("/cart/update/<int:cart_item_id>/<string:action>", methods=["POST"])
def update_cart(cart_item_id, action):

    if not session.get("user_id"):
        return redirect(url_for("auth.login"))

    user_id = session.get("user_id")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # Get current cart item
    cursor.execute(
        """
        SELECT quantity
        FROM cart_items
        WHERE cart_item_id = %s
        AND user_id = %s
        """,
        (cart_item_id, user_id)
    )

    item = cursor.fetchone()

    if item:

        quantity = item["quantity"]

        if action == "increase":
            quantity += 1

        elif action == "decrease":
            quantity -= 1

        # Quantity minimum 1
        if quantity < 1:
            quantity = 1

        cursor.execute(
            """
            UPDATE cart_items
            SET quantity = %s
            WHERE cart_item_id = %s
            AND user_id = %s
            """,
            (quantity, cart_item_id, user_id)
        )

        connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for("cart.view_cart"))

@cart.route("/cart/remove/<int:cart_item_id>", methods=["POST"])
def remove_from_cart(cart_item_id):

    if not session.get("user_id"):
        return redirect(url_for("auth.login"))

    user_id = session.get("user_id")

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        DELETE FROM cart_items
        WHERE cart_item_id = %s
        AND user_id = %s
        """,
        (cart_item_id, user_id)
    )

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for("cart.view_cart"))

# ==============================
# CHECKOUT PAGE
# ==============================

@cart.route("/checkout", methods=["GET"])
def checkout():

    if not session.get("user_id"):
        return redirect(url_for("auth.login"))

    user_id = session.get("user_id")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            cart_items.product_id,
            cart_items.quantity,
            products.title,
            products.price,
            products.image_url
        FROM cart_items
        JOIN products
            ON cart_items.product_id = products.product_id
        WHERE cart_items.user_id = %s
        """,
        (user_id,)
    )

    cart_items = cursor.fetchall()

    if not cart_items:
        cursor.close()
        connection.close()

        return redirect(url_for("cart.view_cart"))

    total_amount = 0

    for item in cart_items:

        item["subtotal"] = (
            float(item["price"]) *
            item["quantity"]
        )

        total_amount += item["subtotal"]

    cursor.close()
    connection.close()

    return render_template(
        "checkout.html",
        cart_items=cart_items,
        total_amount=total_amount
    )


# ==============================
# PLACE ORDER
# ==============================

@cart.route("/order/place", methods=["POST"])
def place_order():

    if not session.get("user_id"):
        return redirect(url_for("auth.login"))

    user_id = session.get("user_id")

    # Delivery details
    full_name = request.form.get("full_name", "").strip()
    phone = request.form.get("phone", "").strip()
    email = request.form.get("email", "").strip()
    address = request.form.get("address", "").strip()
    city = request.form.get("city", "").strip()
    state = request.form.get("state", "").strip()
    pincode = request.form.get("pincode", "").strip()

    # Basic validation
    if not all([
        full_name,
        phone,
        email,
        address,
        city,
        state,
        pincode
    ]):
        return redirect(url_for("cart.checkout"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # Get user's cart
    cursor.execute(
        """
        SELECT
            cart_items.product_id,
            cart_items.quantity,
            products.price
        FROM cart_items
        JOIN products
            ON cart_items.product_id = products.product_id
        WHERE cart_items.user_id = %s
        """,
        (user_id,)
    )

    cart_items = cursor.fetchall()

    if not cart_items:
        cursor.close()
        connection.close()

        return redirect(url_for("cart.view_cart"))

    # Calculate total
    total_amount = 0

    for item in cart_items:

        total_amount += (
            float(item["price"]) *
            item["quantity"]
        )

    # Create order
    cursor.execute(
        """
        INSERT INTO orders
        (
            user_id,
            total_amount,
            order_status,
            full_name,
            phone,
            email,
            address,
            city,
            state,
            pincode
        )
        VALUES
        (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s
        )
        """,
        (
            user_id,
            total_amount,
            "Confirmed",
            full_name,
            phone,
            email,
            address,
            city,
            state,
            pincode
        )
    )

    order_id = cursor.lastrowid

    # Create order items
    for item in cart_items:

        cursor.execute(
            """
            INSERT INTO order_items
            (
                order_id,
                product_id,
                quantity,
                price
            )
            VALUES (%s, %s, %s, %s)
            """,
            (
                order_id,
                item["product_id"],
                item["quantity"],
                item["price"]
            )
        )

    # Record purchase activity
    for item in cart_items:

        cursor.execute(
            """
            INSERT INTO user_activity
            (
                user_id,
                product_id,
                activity_type
            )
            VALUES (%s, %s, %s)
            """,
            (
                user_id,
                item["product_id"],
                "purchase"
            )
        )

    # Clear cart
    cursor.execute(
        """
        DELETE FROM cart_items
        WHERE user_id = %s
        """,
        (user_id,)
    )

    connection.commit()

    cursor.close()
    connection.close()

    # Get payment method
    payment_method = request.form.get(
        "payment_method",
        "Cash on Delivery"
    )

    return render_template(
        "order_success.html",
        order_id=order_id,
        full_name=full_name,
        phone=phone,
        email=email,
        address=address,
        city=city,
        state=state,
        pincode=pincode,
        total_amount=total_amount,
        payment_method=payment_method
    )

@cart.route("/order/cancel/<int:order_id>", methods=["POST"])
def cancel_order(order_id):

    if not session.get("user_id"):
        return redirect(url_for("auth.login"))

    user_id = session.get("user_id")

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        UPDATE orders
        SET order_status = 'Cancelled'
        WHERE order_id = %s
        AND user_id = %s
        AND order_status = 'Confirmed'
        """,
        (order_id, user_id)
    )

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for("cart.my_orders"))

@cart.route("/orders")
def my_orders():

    if not session.get("user_id"):
        return redirect(url_for("auth.login"))

    user_id = session.get("user_id")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # Get all orders
    cursor.execute(
        """
        SELECT
            order_id,
            order_date,
            total_amount,
            order_status,
            full_name,
            phone,
            email,
            address,
            city,
            state,
            pincode
        FROM orders
        WHERE user_id = %s
        ORDER BY order_date DESC
        """,
        (user_id,)
    )

    orders = cursor.fetchall()

    # Get products for each order
    for order in orders:

        cursor.execute(
            """
            SELECT
                order_items.product_id,
                order_items.quantity,
                order_items.price,
                products.title,
                products.image_url
            FROM order_items
            JOIN products
                ON order_items.product_id = products.product_id
            WHERE order_items.order_id = %s
            """,
            (order["order_id"],)
        )

        order["items"] = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "orders.html",
        orders=orders
    )

@cart.route("/cart")
def view_cart():

    if not session.get("user_id"):
        return redirect(url_for("auth.login"))

    user_id = session.get("user_id")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            cart_items.cart_item_id,
            cart_items.quantity,
            products.product_id,
            products.title,
            products.price,
            products.image_url
        FROM cart_items
        JOIN products
        ON cart_items.product_id = products.product_id
        WHERE cart_items.user_id = %s
    """

    cursor.execute(query, (user_id,))
    cart_items = cursor.fetchall()

    total_amount = 0

    for item in cart_items:
        item["subtotal"] = item["price"] * item["quantity"]
        total_amount += item["subtotal"]

    cursor.close()
    connection.close()

    return render_template("cart.html", cart_items=cart_items,total_amount=total_amount)