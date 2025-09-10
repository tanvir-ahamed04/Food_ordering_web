from flask import Flask, request, jsonify, session, render_template, send_from_directory
from flask_mysqldb import MySQL
from flask_bcrypt import Bcrypt
from flask_cors import CORS
import uuid
import datetime
from flask import redirect, url_for

# =====================================================
# Flask App Setup
# =====================================================
app = Flask(__name__, static_folder="static", template_folder="templates")
app.secret_key = "supersecretkey"
CORS(app, supports_credentials=True)

# =====================================================
# MySQL Config (XAMPP default)
# =====================================================
app.config["MYSQL_HOST"] = "localhost"
app.config["MYSQL_USER"] = "root"
app.config["MYSQL_PASSWORD"] = ""
app.config["MYSQL_DB"] = "fooddb"

mysql = MySQL(app)
bcrypt = Bcrypt(app)

# =====================================================
# Serve HTML Pages
# =====================================================
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/login")
def login_page():
    return render_template("login.html")



@app.route("/register")
def register_page():
    return render_template("reg.html")

@app.route("/categories")
def categories_page():
    return render_template("categories.html")

@app.route("/order")
def order_page():
    return render_template("order.html")

@app.route("/contact")
def contact_page():
    return render_template("contact.html")

@app.route("/create-food")
def create_food():
    # Admin only
    if "user_id" not in session or session.get("role") != "admin":
        return "Unauthorized", 403
    return render_template("create-food.html")

# Serve static files (css, js, images)
@app.route('/static/<path:filename>')
def static_files(filename):
    return send_from_directory(app.static_folder, filename)

# =====================================================
# AUTH ROUTES
# =====================================================
@app.route("/api/auth/register", methods=["POST"])
def register():
    data = request.json
    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    confirm_password = data.get("confirm_password")

    if password != confirm_password:
        return jsonify({"error": "Passwords do not match"}), 400

    cur = mysql.connection.cursor()
    cur.execute("SELECT id FROM users WHERE email=%s", (email,))
    if cur.fetchone():
        cur.close()
        return jsonify({"error": "Email already exists"}), 400

    hashed_pw = bcrypt.generate_password_hash(password).decode("utf-8")
    cur.execute("INSERT INTO users (name, email, password_hash, role) VALUES (%s, %s, %s, %s)",
                (name, email, hashed_pw, "user"))
    mysql.connection.commit()
    cur.close()

    return jsonify({"message": "User registered successfully"}), 201

@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request.json
    email = data.get("email")
    password = data.get("password")

    cur = mysql.connection.cursor()
    cur.execute("SELECT id, name, password_hash, role FROM users WHERE email=%s", (email,))
    user = cur.fetchone()
    cur.close()

    if not user:
        return jsonify({"error": "Invalid email"}), 400

    user_id, name, hashed_pw, role = user
    if not bcrypt.check_password_hash(hashed_pw, password):
        return jsonify({"error": "Invalid password"}), 400

    session["user_id"] = user_id
    session["role"] = role
    session["name"] = name

    return jsonify({"message": "Login successful", "user_id": user_id, "name": name, "role": role})

@app.route("/logout")
def logout_page():
    session.clear()
    return redirect(url_for('home'))



# =====================================================
# FOODS ROUTES
# =====================================================
@app.route("/api/foods", methods=["GET"])
def get_foods():
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, name, description, price, image FROM foods ORDER BY id DESC")
    foods = cur.fetchall()
    cur.close()

    food_list = [
        {"id": f[0], "name": f[1], "description": f[2], "price": float(f[3]), "image": f[4]}
        for f in foods
    ]
    return jsonify(food_list)

@app.route("/api/foods", methods=["POST"])
def add_food():
    if "user_id" not in session or session.get("role") != "admin":
        return jsonify({"error": "Unauthorized"}), 403

    data = request.json
    name = data.get("name")
    description = data.get("description")
    price = data.get("price")
    image = data.get("image")

    if not all([name, description, price, image]):
        return jsonify({"error": "All fields are required"}), 400

    cur = mysql.connection.cursor()
    cur.execute(
        "INSERT INTO foods (name, description, price, image) VALUES (%s, %s, %s, %s)",
        (name, description, price, image)
)
    mysql.connection.commit()
    cur.close()

    return jsonify({"message": "Food added successfully"}), 201

@app.route("/foods")
def foods_page():
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, name, description, price, image FROM foods ORDER BY id DESC")
    foods = cur.fetchall()
    cur.close()

    foods_list = [{"id": f[0], "name": f[1], "description": f[2], "price": float(f[3]), "image": f[4]} for f in foods]

    cart_count = 0
    if "user_id" in session:
        cur = mysql.connection.cursor()
        cur.execute("SELECT SUM(quantity) FROM cart WHERE user_id=%s", (session["user_id"],))
        cart_count = cur.fetchone()[0] or 0
        cur.close()

    return render_template("foods.html", foods=foods_list, cart_count=cart_count)

# =====================================================
# CART ROUTES
# =====================================================
@app.route("/api/cart", methods=["GET"])
def get_cart():
    if "user_id" not in session:
        return jsonify({"error": "Login required"}), 403

    user_id = session["user_id"]
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT c.id, f.name, f.price, c.quantity, (f.price * c.quantity) as total
        FROM cart c
        JOIN foods f ON c.food_id = f.id
        WHERE c.user_id=%s
    """, (user_id,))
    cart_items = cur.fetchall()
    cur.close()

    cart = [
        {"cart_id": c[0], "name": c[1], "price": float(c[2]), "quantity": c[3], "total": float(c[4])}
        for c in cart_items
    ]
    return jsonify(cart)

@app.route("/api/cart", methods=["POST"])
def add_to_cart():
    if "user_id" not in session:
        return jsonify({"error": "Login required"}), 403

    user_id = session["user_id"]
    data = request.json
    food_id = data.get("food_id")
    quantity = int(data.get("quantity", 1))

    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO cart (user_id, food_id, quantity) VALUES (%s, %s, %s)",
                (user_id, food_id, quantity))
    mysql.connection.commit()
    cur.close()

    return jsonify({"message": "Item added to cart"}), 201

@app.route("/api/cart/<int:cart_id>", methods=["DELETE"])
def remove_from_cart(cart_id):
    if "user_id" not in session:
        return jsonify({"error": "Login required"}), 403

    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM cart WHERE id=%s AND user_id=%s", (cart_id, session["user_id"]))
    mysql.connection.commit()
    cur.close()

    return jsonify({"message": "Item removed from cart"})

# =====================================================
# ORDER ROUTES
# =====================================================
@app.route("/api/order", methods=["POST"])
def create_order():
    if "user_id" not in session:
        return jsonify({"error": "Login required"}), 403

    user_id = session["user_id"]
    user_name = session["name"]

    ticket = str(uuid.uuid4())[:8]
    order_date = datetime.datetime.now()

    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO orders (user_id, user_name, ticket, order_date) VALUES (%s, %s, %s, %s)",
                (user_id, user_name, ticket, order_date))
    order_id = cur.lastrowid

    cur.execute("SELECT food_id, quantity FROM cart WHERE user_id=%s", (user_id,))
    cart_items = cur.fetchall()

    for food_id, qty in cart_items:
        cur.execute("INSERT INTO order_items (order_id, food_id, quantity) VALUES (%s, %s, %s)",
                    (order_id, food_id, qty))

    cur.execute("DELETE FROM cart WHERE user_id=%s", (user_id,))
    mysql.connection.commit()
    cur.close()

    return jsonify({"message": "Order placed successfully", "order_id": order_id, "ticket": ticket})

@app.route("/api/orders", methods=["GET"])
def get_orders():
    if "user_id" not in session:
        return jsonify({"error": "Login required"}), 403

    user_id = session["user_id"]
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, ticket, order_date FROM orders WHERE user_id=%s", (user_id,))
    orders = cur.fetchall()
    cur.close()

    order_list = [{"order_id": o[0], "ticket": o[1], "order_date": str(o[2])} for o in orders]
    return jsonify(order_list)

# =====================================================
if __name__ == "__main__":
    app.run(debug=True)
