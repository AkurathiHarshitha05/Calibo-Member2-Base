import os
from typing import Any

import mysql.connector
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from mysql.connector import Error

load_dotenv()

app = Flask(__name__)
VALID_STATUSES = {"open", "in_progress", "resolved"}


def get_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "campus_maintenance_tracker"),
    )


def error(message: str, status_code: int):
    return jsonify({"error": message}), status_code


def row_as_dict(row: Any):
    return dict(row) if row is not None else None


def valid_text(value: Any, field: str, max_length: int):
    if not isinstance(value, str) or not value.strip():
        return f"{field} is required and must not be blank."
    if len(value.strip()) > max_length:
        return f"{field} must be at most {max_length} characters."
    return None


def close_resources(cursor=None, connection=None):
    if cursor is not None:
        cursor.close()
    if connection is not None and connection.is_connected():
        connection.close()


@app.get("/health")
def health():
    return jsonify({"status": "ok"}), 200


@app.post("/requests")
def create_request():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("Request body must be a JSON object.", 400)
    for field, max_length in (("location", 100), ("description", 255)):
        message = valid_text(data.get(field), field, max_length)
        if message:
            return error(message, 400)

    connection = cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "INSERT INTO maintenance_requests (location, description, status) VALUES (%s, %s, %s)",
            (data["location"].strip(), data["description"].strip(), "open"),
        )
        request_id = cursor.lastrowid
        connection.commit()
        cursor.execute(
            "SELECT request_id, location, description, status FROM maintenance_requests WHERE request_id = %s",
            (request_id,),
        )
        created = row_as_dict(cursor.fetchone())
        return jsonify(created), 201
    except Error:
        if connection is not None:
            connection.rollback()
        app.logger.exception("Database error creating maintenance request")
        return error("Database operation failed.", 500)
    finally:
        close_resources(cursor, connection)


@app.get("/requests")
def list_requests():
    status = request.args.get("status")
    if status is not None and status not in VALID_STATUSES:
        return error(f"status must be one of: {', '.join(sorted(VALID_STATUSES))}.", 400)
    connection = cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        if status:
            cursor.execute(
                "SELECT request_id, location, description, status FROM maintenance_requests WHERE status = %s ORDER BY request_id",
                (status,),
            )
        else:
            cursor.execute(
                "SELECT request_id, location, description, status FROM maintenance_requests ORDER BY request_id"
            )
        return jsonify([row_as_dict(row) for row in cursor.fetchall()]), 200
    except Error:
        app.logger.exception("Database error listing maintenance requests")
        return error("Database operation failed.", 500)
    finally:
        close_resources(cursor, connection)


@app.patch("/requests/<int:request_id>/status")
def update_status(request_id: int):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("Request body must be a JSON object.", 400)
    status = data.get("status")
    if not isinstance(status, str) or status not in VALID_STATUSES:
        return error(f"status must be one of: {', '.join(sorted(VALID_STATUSES))}.", 400)

    connection = cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "UPDATE maintenance_requests SET status = %s WHERE request_id = %s",
            (status, request_id),
        )
        if cursor.rowcount == 0:
            connection.rollback()
            return error("Maintenance request not found.", 404)
        connection.commit()
        cursor.execute(
            "SELECT request_id, location, description, status FROM maintenance_requests WHERE request_id = %s",
            (request_id,),
        )
        updated = row_as_dict(cursor.fetchone())
        if updated is None:
            return error("Maintenance request not found.", 404)
        return jsonify(updated), 200
    except Error:
        if connection is not None:
            connection.rollback()
        app.logger.exception("Database error updating maintenance request")
        return error("Database operation failed.", 500)
    finally:
        close_resources(cursor, connection)


@app.errorhandler(404)
def route_not_found(_exception):
    return error("Endpoint not found.", 404)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=False)
