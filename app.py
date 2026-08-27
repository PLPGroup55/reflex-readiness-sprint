from flask import Flask, request, jsonify, render_template
from database import get_connection, initialize_database

app = Flask(__name__)


initialize_database()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/deliveries", methods=["POST"])
def create_delivery():
    data = request.get_json()

    connection = get_connection()

    cursor = connection.execute("""
        INSERT INTO deliveries (
            customer_name,
            customer_phone,
            address,
            item_description
        )
        VALUES (?, ?, ?, ?)
    """, (
        data["customer_name"],
        data["customer_phone"],
        data["address"],
        data["item_description"]
    ))

    connection.commit()

    delivery_id = cursor.lastrowid

    connection.close()

    return jsonify({
        "message": "Delivery created successfully",
        "delivery_id": delivery_id
    }), 201

@app.route("/deliveries", methods=["GET"])
def get_deliveries():
    connection = get_connection()

    deliveries = connection.execute("""
        SELECT *
        FROM deliveries
        ORDER BY created_at DESC
    """).fetchall()

    connection.close()

    return jsonify([dict(delivery) for delivery in deliveries]), 200


@app.route("/users", methods=["POST"])
def create_user():
    data = request.get_json()

    connection = get_connection()

    cursor = connection.execute("""
        INSERT INTO users (name, phone, role)
        VALUES (?, ?, ?)
    """, (
        data["name"],
        data["phone"],
        data["role"]
    ))

    connection.commit()

    user_id = cursor.lastrowid

    connection.close()

    return jsonify({
        "message": "User created successfully",
        "user_id": user_id
    }), 201

@app.route("/deliveries/<int:delivery_id>/assign", methods=["PATCH"])
def assign_rider(delivery_id):
    data = request.get_json()

    rider_id = data.get("rider_id")

    if not rider_id:
        return jsonify({
            "error": "rider_id is required"
        }), 400

    connection = get_connection()

    rider = connection.execute("""
        SELECT id, name
        FROM users
        WHERE id = ? AND role = 'RIDER'
    """, (rider_id,)).fetchone()

    if not rider:
        connection.close()
        return jsonify({
            "error": "Rider not found"
        }), 404

    delivery = connection.execute("""
        SELECT id, status
        FROM deliveries
        WHERE id = ?
    """, (delivery_id,)).fetchone()

    if not delivery:
        connection.close()
        return jsonify({
            "error": "Delivery not found"
        }), 404

    if delivery["status"] != "REQUESTED":
        connection.close()
        return jsonify({
            "error": "Only REQUESTED deliveries can be assigned"
        }), 400

    connection.execute("""
        UPDATE deliveries
        SET rider_id = ?,
            status = 'ASSIGNED',
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (rider_id, delivery_id))

    connection.commit()
    connection.close()

    return jsonify({
        "message": "Rider assigned successfully",
        "delivery_id": delivery_id,
        "rider_id": rider_id,
        "status": "ASSIGNED"
    }), 200

@app.route("/deliveries/<int:delivery_id>/status", methods=["PATCH"])
def update_delivery_status(delivery_id):
    data = request.get_json()

    new_status = data.get("status")

    allowed_statuses = ["PICKED_UP", "DELIVERED"]

    if new_status not in allowed_statuses:
        return jsonify({
            "error": "Invalid status"
        }), 400

    connection = get_connection()

    delivery = connection.execute("""
        SELECT id, status, rider_id
        FROM deliveries
        WHERE id = ?
    """, (delivery_id,)).fetchone()

    if not delivery:
        connection.close()
        return jsonify({
            "error": "Delivery not found"
        }), 404

    current_status = delivery["status"]

    if new_status == "PICKED_UP" and current_status != "ASSIGNED":
        connection.close()
        return jsonify({
            "error": "Delivery must be ASSIGNED before it can be picked up"
        }), 400

    if new_status == "DELIVERED" and current_status != "PICKED_UP":
        connection.close()
        return jsonify({
            "error": "Delivery must be PICKED_UP before it can be delivered"
        }), 400

    connection.execute("""
        UPDATE deliveries
        SET status = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (new_status, delivery_id))

    connection.commit()
    connection.close()

    return jsonify({
        "message": "Delivery status updated successfully",
        "delivery_id": delivery_id,
        "status": new_status
    }), 200

if __name__ == "__main__":
    app.run(debug=True)