from flask import Blueprint, render_template, request, redirect, url_for, session
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash

from config import DB_CONFIG


auth = Blueprint("auth", __name__)


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


# =========================
# REGISTER
# =========================

@auth.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        hashed_password = generate_password_hash(password)

        connection = get_db_connection()
        cursor = connection.cursor()

        try:

            query = """
                INSERT INTO users (name, email, password)
                VALUES (%s, %s, %s)
            """

            cursor.execute(
                query,
                (name, email, hashed_password)
            )

            connection.commit()

            return redirect(url_for("auth.login"))

        except mysql.connector.IntegrityError:

            return "❌ Email already registered!"

        finally:

            cursor.close()
            connection.close()

    return render_template("register.html")


# =========================
# LOGIN
# =========================

@auth.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT *
            FROM users
            WHERE email = %s
        """

        cursor.execute(query, (email,))

        user = cursor.fetchone()

        cursor.close()
        connection.close()

        if user and check_password_hash(
            user["password"],
            password
        ):

            # Store user information in session
            session["user_id"] = user["user_id"]
            session["user_name"] = user["name"]
            session["role"] = user["role"]

            # Admin → Admin Dashboard
            if user["role"] == "admin":
                return redirect(url_for("admin.dashboard"))

            # Normal user → Home
            return redirect(url_for("home"))

        return "❌ Invalid email or password!"

    return render_template("login.html")


# =========================
# LOGOUT
# =========================

@auth.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("home"))