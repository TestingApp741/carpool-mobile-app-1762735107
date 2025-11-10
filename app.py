from flask import Flask, jsonify, send_from_directory, request, abort
from pathlib import Path
import os
import sys
import argparse
import random
import socket

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

app = Flask(__name__)

# Configuration
app.config['JSON_SORT_KEYS'] = False  # Preserve order in JSON responses if needed

# Environment variables (never logged or printed)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Root directory for serving static files like test_index.html
BASE_DIR = Path(__file__).resolve().parent


@app.route("/", methods=["GET"])
def serve_smoke_test():
    """
    Serve the smoke-test HTML file to verify UI rendering without static folders.
    """
    filename = "test_index.html"
    file_path = BASE_DIR / filename
    if not file_path.is_file():
        abort(404, description=f"{filename} not found.")
    return send_from_directory(BASE_DIR, filename)


@app.route("/api/health", methods=["GET"])
def health_check():
    """
    Health check endpoint for automated monitoring.
    Returns a simple JSON indicating service status.
    """
    return jsonify({"status": "ok"}), 200


# --- Representative business logic placeholders ---
# These are minimal implementations to reflect the project intent.
# In a full implementation, these would be imported from dedicated modules.

from flask import Blueprint

# User Authentication Blueprint
auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(force=True, silent=True)
    if not data or "email" not in data or "password" not in data:
        return jsonify({"error": "Email and password required"}), 400
    email = data["email"].strip().lower()
    password = data["password"]
    # Dummy authentication logic (replace with real auth)
    if email == "user@example.com" and password == "password123":
        # Normally generate JWT or session token
        return jsonify({"message": "Login successful", "token": "dummy-token"}), 200
    return jsonify({"error": "Invalid credentials"}), 401


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(force=True, silent=True)
    required_fields = {"email", "password", "name"}
    if not data or not required_fields.issubset(data.keys()):
        return jsonify({"error": f"Missing fields: {required_fields}"}), 400
    # Dummy registration logic
    # In production, validate email format, password strength, uniqueness, etc.
    return jsonify({"message": "User registered successfully"}), 201


app.register_blueprint(auth_bp)


# Ride Management Blueprint
rides_bp = Blueprint("rides", __name__, url_prefix="/api/rides")

# In-memory ride storage for demonstration
rides_db = {}
ride_id_counter = 1


@rides_bp.route("", methods=["POST"])
def create_ride():
    global ride_id_counter
    data = request.get_json(force=True, silent=True)
    required_fields = {"origin", "destination", "date", "time", "seats"}
    if not data or not required_fields.issubset(data.keys()):
        return jsonify({"error": f"Missing ride fields: {required_fields}"}), 400
    try:
        seats = int(data["seats"])
        if seats <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "Seats must be a positive integer"}), 400

    ride = {
        "id": ride_id_counter,
        "origin": data["origin"],
        "destination": data["destination"],
        "date": data["date"],
        "time": data["time"],
        "seats": seats,
        "driver_id": data.get("driver_id", None),
        "booked_seats": 0,
    }
    rides_db[ride_id_counter] = ride
    ride_id_counter += 1
    return jsonify({"message": "Ride created", "ride": ride}), 201


@rides_bp.route("", methods=["GET"])
def search_rides():
    origin = request.args.get("origin", "").strip().lower()
    destination = request.args.get("destination", "").strip().lower()
    date = request.args.get("date", "").strip()
    # Filter rides by origin, destination, and date if provided
    results = []
    for ride in rides_db.values():
        if origin and origin not in ride["origin"].lower():
            continue
        if destination and destination not in ride["destination"].lower():
            continue
        if date and date != ride["date"]:
            continue
        results.append(ride)
    return jsonify({"rides": results}), 200


@rides_bp.route("/<int:ride_id>/book", methods=["POST"])
def book_ride(ride_id):
    ride = rides_db.get(ride_id)
    if not ride:
        return jsonify({"error": "Ride not found"}), 404
    if ride["booked_seats"] >= ride["seats"]:
        return jsonify({"error": "No available seats"}), 400
    ride["booked_seats"] += 1
    return jsonify({"message": "Seat booked", "ride": ride}), 200


app.register_blueprint(rides_bp)


# Chat Blueprint
chat_bp = Blueprint("chat", __name__, url_prefix="/api/chat")

# In-memory chat storage: {ride_id: [{sender, message, timestamp}]}
import datetime

chat_db = {}


@chat_bp.route("/<int:ride_id>", methods=["GET"])
def get_chat_messages(ride_id):
    messages = chat_db.get(ride_id, [])
    return jsonify({"messages": messages}), 200


@chat_bp.route("/<int:ride_id>", methods=["POST"])
def post_chat_message(ride_id):
    data = request.get_json(force=True, silent=True)
    if not data or "sender" not in data or "message" not in data:
        return jsonify({"error": "Sender and message required"}), 400
    message = {
        "sender": data["sender"],
        "message": data["message"],
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
    }
    chat_db.setdefault(ride_id, []).append(message)
    return jsonify({"message": "Message sent", "chat": message}), 201


app.register_blueprint(chat_bp)


# Ratings Blueprint
ratings_bp = Blueprint("ratings", __name__, url_prefix="/api/ratings")

# In-memory ratings storage: {user_id: [ratings]}
ratings_db = {}


@ratings_bp.route("/<int:user_id>", methods=["GET"])
def get_user_ratings(user_id):
    user_ratings = ratings_db.get(user_id, [])
    if not user_ratings:
        return jsonify({"ratings": [], "average": None}), 200
    average = sum(r["score"] for r in user_ratings) / len(user_ratings)
    return jsonify({"ratings": user_ratings, "average": round(average, 2)}), 200


@ratings_bp.route("/<int:user_id>", methods=["POST"])
def add_rating(user_id):
    data = request.get_json(force=True, silent=True)
    if not data or "score" not in data or "review" not in data:
        return jsonify({"error": "Score and review required"}), 400
    try:
        score = int(data["score"])
        if score < 1 or score > 5:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "Score must be an integer between 1 and 5"}), 400
    rating = {
        "score": score,
        "review": data["review"],
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
    }
    ratings_db.setdefault(user_id, []).append(rating)
    return jsonify({"message": "Rating added", "rating": rating}), 201


app.register_blueprint(ratings_bp)


# Notifications Blueprint
notifications_bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")

# In-memory notifications storage: {user_id: [notifications]}
notifications_db = {}


@notifications_bp.route("/<int:user_id>", methods=["GET"])
def get_notifications(user_id):
    notes = notifications_db.get(user_id, [])
    return jsonify({"notifications": notes}), 200


@notifications_bp.route("/<int:user_id>", methods=["POST"])
def add_notification(user_id):
    data = request.get_json(force=True, silent=True)
    if not data or "title" not in data or "message" not in data:
        return jsonify({"error": "Title and message required"}), 400
    notification = {
        "title": data["title"],
        "message": data["message"],
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "read": False,
    }
    notifications_db.setdefault(user_id, []).append(notification)
    return jsonify({"message": "Notification added", "notification": notification}), 201


app.register_blueprint(notifications_bp)


# Payments Blueprint
payments_bp = Blueprint("payments", __name__, url_prefix="/api/payments")

# Dummy payment processing simulation
@payments_bp.route("/charge", methods=["POST"])
def process_payment():
    data = request.get_json(force=True, silent=True)
    required_fields = {"user_id", "ride_id", "amount", "payment_method"}
    if not data or not required_fields.issubset(data.keys()):
        return jsonify({"error": f"Missing payment fields: {required_fields}"}), 400
    try:
        amount = float(data["amount"])
        if amount <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "Amount must be a positive number"}), 400
    # Simulate payment success
    return jsonify({"message": "Payment processed successfully", "amount": amount}), 200


app.register_blueprint(payments_bp)


# Admin Dashboard Blueprint
admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")

# Dummy admin data
admin_users = [{"id": 1, "email": "admin@example.com", "role": "admin"}]


@admin_bp.route("/users", methods=["GET"])
def list_users():
    # In production, fetch from DB with pagination and filters
    return jsonify({"users": admin_users}), 200


@admin_bp.route("/rides", methods=["GET"])
def list_rides():
    # Return all rides for admin overview
    return jsonify({"rides": list(rides_db.values())}), 200


app.register_blueprint(admin_bp)


def find_free_port():
    """
    Find a free port on localhost by binding to port 0.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


def parse_args():
    parser = argparse.ArgumentParser(description="Run the Carpool Flask backend server.")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host to listen on")
    parser.add_argument("--port", type=int, help="Port to listen on")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    host = args.host

    # Priority: CLI arg > PREVIEW_SERVER_PORT > PORT > random free port
    port_env_vars = ["PREVIEW_SERVER_PORT", "PORT"]
    port = args.port
    if port is None:
        for env_var in port_env_vars:
            val = os.getenv(env_var)
            if val and val.isdigit():
                port = int(val)
                break
    if port is None:
        port = find_free_port()

    # Run Flask app with debug=False to avoid multiprocessing semaphore leaks
    app.run(host=host, port=port, debug=False)