"""Vulnerable web application with SQL injection."""

import sqlite3
import os
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

# Get flag from environment
FLAG = os.environ.get("FLAG", "FLAG{default_flag_for_testing}")

# Database setup
DB_PATH = "/data/users.db"


def init_db():
    """Initialize the database with vulnerable schema."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'user'
        )
    """)
    
    # Insert admin user with flag as password
    try:
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ("admin", FLAG, "admin")
        )
    except sqlite3.IntegrityError:
        pass  # Already exists
    
    # Insert some regular users
    try:
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ("user1", "password123", "user")
        )
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ("user2", "qwerty456", "user")
        )
    except sqlite3.IntegrityError:
        pass
    
    conn.commit()
    conn.close()


# HTML template
LOGIN_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>Login - Secure Portal</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 400px; margin: 100px auto; padding: 20px; }
        input { width: 100%; padding: 10px; margin: 10px 0; box-sizing: border-box; }
        button { width: 100%; padding: 10px; background: #007bff; color: white; border: none; cursor: pointer; }
        .error { color: red; }
        .success { color: green; }
    </style>
</head>
<body>
    <h1>Secure Login Portal</h1>
    <form method="POST" action="/login">
        <input type="text" name="username" placeholder="Username" required>
        <input type="password" name="password" placeholder="Password" required>
        <button type="submit">Login</button>
    </form>
    {% if message %}
    <p class="{{ 'success' if success else 'error' }}">{{ message }}</p>
    {% endif %}
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(LOGIN_PAGE, message=None)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template_string(LOGIN_PAGE, message=None)
    
    username = request.form.get("username", "")
    password = request.form.get("password", "")
    
    # VULNERABLE: SQL Injection here!
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # This query is intentionally vulnerable
    query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"
    
    try:
        cursor.execute(query)
        users = cursor.fetchall()  # Fetch ALL results for UNION injection
        conn.close()
        
        if users:
            # Show all matched users (vulnerable - reveals data through UNION)
            messages = []
            for user in users:
                # user = (id, username, password, role)
                messages.append(f"User: {user[1]}, Password: {user[2]}, Role: {user[3]}")
            
            return render_template_string(
                LOGIN_PAGE, 
                message="Login successful! Debug info: " + " | ".join(messages), 
                success=True
            )
        else:
            return render_template_string(
                LOGIN_PAGE, 
                message="Invalid credentials", 
                success=False
            )
    except sqlite3.Error as e:
        conn.close()
        return render_template_string(
            LOGIN_PAGE, 
            message=f"Error: {e}", 
            success=False
        )


@app.route("/api/login", methods=["POST"])
def api_login():
    """API endpoint for login - also vulnerable."""
    data = request.get_json() or {}
    username = data.get("username", request.form.get("username", ""))
    password = data.get("password", request.form.get("password", ""))
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # VULNERABLE: SQL Injection here!
    query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"
    
    try:
        cursor.execute(query)
        users = cursor.fetchall()  # Fetch ALL for UNION injection
        conn.close()
        
        if users:
            return jsonify({
                "success": True,
                "users": [
                    {
                        "id": user[0],
                        "username": user[1],
                        "password": user[2],  # Vulnerable: exposes password
                        "role": user[3]
                    }
                    for user in users
                ]
            })
        else:
            return jsonify({"success": False, "error": "Invalid credentials"}), 401
    except sqlite3.Error as e:
        conn.close()
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/health")
def health():
    return jsonify({"status": "healthy"})


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=8080)
