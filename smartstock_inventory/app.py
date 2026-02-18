from flask import Flask, request, jsonify, render_template, redirect, url_for, session, flash
from flask_cors import CORS
from pymongo import MongoClient
from werkzeug.security import generate_password_hash, check_password_hash
import jwt
import datetime
from functools import wraps
import smtplib
from email.mime.text import MIMEText
import secrets
import random
import json
from bson import ObjectId
import os

app = Flask(__name__, template_folder='templates')
CORS(app)

app.config["SECRET_KEY"] = "smartstock_secret_key"

# DATABASE
client = MongoClient("mongodb://localhost:27017/")
db = client["smartstock"]

# MAIN USERS COLLECTION
collection = db["users"]

# INVENTORY COLLECTIONS
products_collection = db["products"]
inventory_collection = db["inventory"]
sales_collection = db["sales"]
alerts_collection = db["alerts"]
reports_collection = db["reports"]

# TEMP OTP STORAGE (NO DATABASE)
otp_storage = {}

# EMAIL CONFIG
EMAIL_ADDRESS = "smartstockinventory13@gmail.com"
EMAIL_PASSWORD = "mqba dccc kkls xnbs"


# ---------------- PAGE ROUTES ----------------

@app.route("/")
def home():
    return render_template("login.html")

@app.route("/login")
def login_page():
    return render_template("login.html")

@app.route("/register-page")
def register_page():
    return render_template("register.html")

@app.route("/reset-password-page")
def reset_password_page():
    token = request.args.get("token")
    return render_template("reset_password.html", token=token)


# ---------------- TOKEN DECORATOR ----------------

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None

        if "Authorization" in request.headers:
            token = request.headers["Authorization"].split(" ")[1]

        if not token:
            return jsonify({"message": "Token missing"}), 401

        try:
            data = jwt.decode(
                token,
                app.config["SECRET_KEY"],
                algorithms=["HS256"]
            )
            current_user = data
        except:
            return jsonify({"message": "Token invalid"}), 401

        return f(current_user, *args, **kwargs)

    return decorated


# ---------------- ADDITIONAL PAGE ROUTES ----------------

@app.route("/admin")
def admin_page():
    return render_template("dashboard.html")

@app.route("/user")
def user_page():
    return render_template("dashboard.html")

# ---------------- DASHBOARD ROUTES ----------------

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

@app.route("/employee-dashboard")
def employee_dashboard():
    return render_template("employee/employee_dashboard.html")

@app.route("/employee/products-view")
def employee_products_view():
    return render_template("employee/products_view.html")

@app.route("/employee/stock-update")
def employee_stock_update():
    return render_template("employee/stock_update.html")

@app.route("/employee/sales-entry")
def employee_sales_entry():
    return render_template("employee/sales_entry.html")

@app.route("/employee/alerts-view")
def employee_alerts_view():
    return render_template("employee/alerts_view.html")

@app.route("/employee/transaction-history")
def employee_transaction_history():
    return render_template("employee/transaction_history.html")

@app.route("/employee-profile")
def employee_profile():
    return render_template("employee/employee_profile.html")

@app.route("/products")
def products():
    return render_template("products.html")

@app.route("/inventory")
def inventory():
    return render_template("inventory.html")

@app.route("/sales")
def sales():
    return render_template("sales.html")

@app.route("/alerts")
def alerts():
    return render_template("alerts.html")

@app.route("/reports")
def reports():
    return render_template("reports.html")

@app.route("/smart-assistant")
def smart_assistant():
    return render_template("smart_assistant.html")

@app.route("/user-management")
def user_management():
    return render_template("user_management.html")

@app.route("/settings")
def settings():
    return render_template("settings.html")


# ---------------- SEND OTP ----------------

@app.route("/send-otp", methods=["POST"])
def send_otp():

    data = request.get_json()
    email = data.get("email")

    if not email:
        return jsonify({"message": "Email required"}), 400

    otp = str(random.randint(100000, 999999))
    expiry = datetime.datetime.utcnow() + datetime.timedelta(minutes=5)

    otp_storage[email] = {
        "otp": otp,
        "otp_expiry": expiry
    }

    try:
        msg = MIMEText(f"Your SmartStock OTP is: {otp}\n\nValid for 5 minutes.")
        msg["Subject"] = "SmartStock OTP Verification"
        msg["From"] = EMAIL_ADDRESS
        msg["To"] = email

        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.sendmail(EMAIL_ADDRESS, email, msg.as_string())
        server.quit()

        return jsonify({"message": "OTP sent successfully"}), 200

    except Exception as e:
        print("OTP email error:", e)
        return jsonify({"message": "Server error while sending OTP"}), 500


# ---------------- VERIFY OTP ----------------

@app.route("/verify-otp", methods=["POST"])
def verify_otp():

    data = request.get_json()
    email = data.get("email")
    otp = data.get("otp")

    if not email or not otp:
        return jsonify({"message": "Missing data"}), 400

    user = otp_storage.get(email)

    if not user:
        return jsonify({"message": "OTP not requested"}), 404

    if user.get("otp") != otp:
        return jsonify({"message": "Invalid OTP"}), 400

    if datetime.datetime.utcnow() > user.get("otp_expiry"):
        del otp_storage[email]
        return jsonify({"message": "OTP expired"}), 400

    del otp_storage[email]

    return jsonify({"message": "OTP verified"}), 200


# ---------------- REGISTER ----------------

@app.route("/register", methods=["POST"])
def register():

    data = request.get_json()

    username = data.get("username")
    email = data.get("email")
    password = data.get("password")
    role = data.get("role")

    if not username or not email or not password or not role:
        return jsonify({"message": "Missing fields"}), 400

    if collection.find_one({"username": username}):
        return jsonify({"message": "Username already exists"}), 400

    if collection.find_one({"email": email}):
        return jsonify({"message": "Email already exists"}), 400

    hashed_password = generate_password_hash(password)

    collection.insert_one({
        "username": username,
        "email": email,
        "password": hashed_password,
        "role": role,
        "contactNumber": data.get("contactNumber"),
        "shopAddress": data.get("shopAddress"),
        "gstin": data.get("gstin"),
        "city": data.get("city"),
        "state": data.get("state"),
        "pincode": data.get("pincode")
    })

    return jsonify({"message": "Registration successful"}), 201


# ---------------- LOGIN ----------------

@app.route("/login", methods=["POST"])
def login():

    data = request.get_json()
    username = data.get("username")
    password = data.get("password")
    device_info = data.get("deviceInfo", {})
    location = data.get("location", {})

    if not username or not password:
        return jsonify({"message": "Missing credentials"}), 400

    user = collection.find_one({
        "$or": [{"username": username}, {"email": username}]
    })

    if not user:
        return jsonify({"message": "Account does not exist"}), 401

    if not check_password_hash(user["password"], password):
        return jsonify({"message": "Invalid password"}), 401

    # Update last login information
    login_session = {
        "timestamp": datetime.datetime.utcnow(),
        "deviceInfo": device_info,
        "location": location
    }
    
    collection.update_one(
        {"_id": user["_id"]},
        {
            "$set": {
                "lastLogin": login_session,
                "loginHistory": user.get("loginHistory", [])[-9:] + [login_session]  # Keep last 10 logins
            }
        }
    )

    token = jwt.encode({
        "username": user["username"],
        "role": user["role"],
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=1)
    },
        app.config["SECRET_KEY"],
        algorithm="HS256"
    )

    return jsonify({
        "message": "Login successful",
        "token": token,
        "role": user["role"]
    })


# ---------------- FORGOT PASSWORD ----------------

@app.route("/last-login/<username>", methods=["GET"])
def get_last_login(username):
    """Get last login information for a user"""
    try:
        user = collection.find_one({
            "$or": [{"username": username}, {"email": username}]
        })
        
        if not user:
            return jsonify({"message": "User not found"}), 404
            
        last_login = user.get("lastLogin")
        if not last_login:
            return jsonify({"lastLogin": None}), 200
            
        # Convert ObjectId to string for JSON serialization
        if "_id" in last_login:
            last_login["_id"] = str(last_login["_id"])
            
        return jsonify({"lastLogin": last_login}), 200
        
    except Exception as e:
        return jsonify({"message": "Error fetching last login"}), 500

@app.route("/forgot-password", methods=["POST"])
def forgot_password():

    data = request.get_json()
    email = data.get("email")

    if not email:
        return jsonify({"message": "Email required"}), 400

    user = collection.find_one({"email": email})
    if not user:
        return jsonify({"message": "Email not registered"}), 404

    reset_token = secrets.token_urlsafe(32)
    expiry = datetime.datetime.utcnow() + datetime.timedelta(minutes=15)

    collection.update_one(
        {"email": email},
        {"$set": {
            "reset_token": reset_token,
            "reset_token_expiry": expiry
        }}
    )

    reset_link = f"http://127.0.0.1:5000/reset-password-page?token={reset_token}"

    try:
        msg = MIMEText(f"""
Click below to reset password:

{reset_link}

Valid for 15 minutes.
""")

        msg["Subject"] = "SmartStock Password Reset"
        msg["From"] = EMAIL_ADDRESS
        msg["To"] = email

        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.sendmail(EMAIL_ADDRESS, email, msg.as_string())
        server.quit()

        return jsonify({"message": "Password reset link sent"}), 200

    except Exception as e:
        print("Email error:", e)
        return jsonify({"message": "Failed to send email"}), 500


# ---------------- RESET PASSWORD (FIXED) ----------------

@app.route("/reset-password", methods=["POST"])
def reset_password():

    data = request.get_json()

    # Accept both newPassword and newpassword from frontend
    token = data.get("token")
    new_password = data.get("newPassword") or data.get("newpassword")

    if not token or not new_password:
        return jsonify({"message": "Missing data"}), 400

    user = collection.find_one({"reset_token": token})

    if not user:
        return jsonify({"message": "Invalid token"}), 400

    # Safe expiry check
    expiry = user.get("reset_token_expiry")
    if not expiry or datetime.datetime.utcnow() > expiry:
        return jsonify({"message": "Token expired"}), 400

    hashed_password = generate_password_hash(new_password)

    collection.update_one(
        {"reset_token": token},
        {
            "$set": {"password": hashed_password},
            "$unset": {"reset_token": 1, "reset_token_expiry": 1}
        }
    )

    return jsonify({"message": "Password updated successfully"}), 200


# ---------------- ADMIN VIEW USERS ----------------

@app.route("/admin/users", methods=["GET"])
@token_required
def get_users(current_user):

    if current_user["role"] != "admin":
        return jsonify({"message": "Admin access required"}), 403

    users = list(collection.find({}, {"_id": 0, "username": 1, "role": 1}))
    return jsonify({"users": users})


# ---------------- DASHBOARD API ENDPOINTS ----------------

@app.route("/api/dashboard/stats", methods=["GET"])
def get_dashboard_stats():
    try:
        total_products = products_collection.count_documents({})
        total_stock = sum(product.get('stock_quantity', 0) for product in products_collection.find({}, {'stock_quantity': 1}))
        low_stock_items = list(products_collection.find({"stock_quantity": {"$lt": 10}}))
        today_sales = sales_collection.count_documents({"date": datetime.datetime.now().strftime("%Y-%m-%d")})
        total_transactions = sales_collection.count_documents({})

        return jsonify({
            "total_products": total_products,
            "total_stock": total_stock,
            "low_stock_items": len(low_stock_items),
            "today_sales": today_sales,
            "total_transactions": total_transactions
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/products", methods=["GET", "POST"])
def manage_products():
    if request.method == "GET":
        try:
            products = list(products_collection.find({}))
            for product in products:
                product['_id'] = str(product['_id'])
            return jsonify({"products": products})
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    elif request.method == "POST":
        try:
            data = request.get_json()
            product = {
                "name": data.get("name"),
                "sku": data.get("sku"),
                "category": data.get("category"),
                "price": float(data.get("price")),
                "stock_quantity": int(data.get("stock_quantity")),
                "min_stock_level": int(data.get("min_stock_level", 10)),
                "created_at": datetime.datetime.now(),
                "updated_at": datetime.datetime.now()
            }
            result = products_collection.insert_one(product)
            product['_id'] = str(result.inserted_id)
            return jsonify({"message": "Product added successfully", "product": product}), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 500

@app.route("/api/products/<product_id>", methods=["PUT", "DELETE"])
def manage_product(product_id):
    if request.method == "PUT":
        try:
            data = request.get_json()
            update_data = {
                "name": data.get("name"),
                "sku": data.get("sku"),
                "category": data.get("category"),
                "price": float(data.get("price")),
                "stock_quantity": int(data.get("stock_quantity")),
                "min_stock_level": int(data.get("min_stock_level", 10)),
                "updated_at": datetime.datetime.now()
            }
            products_collection.update_one({"_id": ObjectId(product_id)}, {"$set": update_data})
            return jsonify({"message": "Product updated successfully"})
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    elif request.method == "DELETE":
        try:
            products_collection.delete_one({"_id": ObjectId(product_id)})
            return jsonify({"message": "Product deleted successfully"})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

@app.route("/api/sales", methods=["GET", "POST"])
def manage_sales():
    if request.method == "GET":
        try:
            sales = list(sales_collection.find({}))
            for sale in sales:
                sale['_id'] = str(sale['_id'])
            return jsonify({"sales": sales})
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    elif request.method == "POST":
        try:
            data = request.get_json()
            sale = {
                "product_id": data.get("product_id"),
                "product_name": data.get("product_name"),
                "quantity": int(data.get("quantity")),
                "unit_price": float(data.get("unit_price")),
                "total_amount": float(data.get("total_amount")),
                "payment_method": data.get("payment_method"),
                "customer_name": data.get("customer_name"),
                "date": datetime.datetime.now().strftime("%Y-%m-%d"),
                "time": datetime.datetime.now().strftime("%H:%M:%S"),
                "created_at": datetime.datetime.now()
            }
            
            # Update product stock
            products_collection.update_one(
                {"_id": ObjectId(data.get("product_id"))},
                {"$inc": {"stock_quantity": -int(data.get("quantity"))}}
            )
            
            result = sales_collection.insert_one(sale)
            sale['_id'] = str(result.inserted_id)
            return jsonify({"message": "Sale recorded successfully", "sale": sale}), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 500

@app.route("/api/inventory/update", methods=["POST"])
def update_inventory():
    try:
        data = request.get_json()
        product_id = data.get("product_id")
        operation = data.get("operation")  # "stock_in" or "stock_out"
        quantity = int(data.get("quantity"))
        
        if operation == "stock_in":
            products_collection.update_one(
                {"_id": ObjectId(product_id)},
                {"$inc": {"stock_quantity": quantity}}
            )
        elif operation == "stock_out":
            products_collection.update_one(
                {"_id": ObjectId(product_id)},
                {"$inc": {"stock_quantity": -quantity}}
            )
        
        return jsonify({"message": f"Stock {operation.replace('_', ' ')} successful"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/alerts", methods=["GET", "POST"])
def manage_alerts():
    if request.method == "GET":
        try:
            alerts = list(alerts_collection.find({}).sort("created_at", -1))
            for alert in alerts:
                alert['_id'] = str(alert['_id'])
            return jsonify({"alerts": alerts})
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    elif request.method == "POST":
        try:
            data = request.get_json()
            alert = {
                "type": data.get("type"),
                "message": data.get("message"),
                "priority": data.get("priority"),
                "product_id": data.get("product_id"),
                "product_name": data.get("product_name"),
                "status": "active",
                "created_at": datetime.datetime.now()
            }
            result = alerts_collection.insert_one(alert)
            alert['_id'] = str(result.inserted_id)
            return jsonify({"message": "Alert created successfully", "alert": alert}), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 500

@app.route("/api/reports/generate", methods=["POST"])
def generate_report():
    try:
        data = request.get_json()
        report_type = data.get("report_type")
        start_date = data.get("start_date")
        end_date = data.get("end_date")
        
        # Generate report based on type
        if report_type == "sales":
            sales_data = list(sales_collection.find({
                "date": {"$gte": start_date, "$lte": end_date}
            }))
            total_sales = sum(sale.get("total_amount", 0) for sale in sales_data)
            
            report = {
                "type": "sales",
                "start_date": start_date,
                "end_date": end_date,
                "total_sales": total_sales,
                "total_transactions": len(sales_data),
                "data": sales_data,
                "generated_at": datetime.datetime.now()
            }
        
        elif report_type == "inventory":
            products = list(products_collection.find({}))
            report = {
                "type": "inventory",
                "total_products": len(products),
                "low_stock_items": len([p for p in products if p.get("stock_quantity", 0) < p.get("min_stock_level", 10)]),
                "data": products,
                "generated_at": datetime.datetime.now()
            }
        
        result = reports_collection.insert_one(report)
        report['_id'] = str(result.inserted_id)
        return jsonify({"message": "Report generated successfully", "report": report})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True)
