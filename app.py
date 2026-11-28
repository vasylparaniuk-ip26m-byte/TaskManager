
import os
import sqlite3

from flask import Flask, jsonify, request, g


def create_app(test_config=None):
    app = Flask(__name__)

    app.config.from_mapping(
        DATABASE=os.path.join(app.instance_path, "tasks.sqlite3")
    )

    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)

    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(error=None):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def init_db():
        db = get_db()
        db.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                completed INTEGER NOT NULL DEFAULT 0
            )
        """)
        db.commit()

    with app.app_context():
        init_db()

    @app.route("/tasks", methods=["GET"])
    def get_tasks():
        tasks = get_db().execute(
            "SELECT * FROM tasks ORDER BY id"
        ).fetchall()

        return jsonify([dict(task) for task in tasks]), 200

    @app.route("/tasks/<int:task_id>", methods=["GET"])
    def get_task(task_id):
        task = get_db().execute(
            "SELECT * FROM tasks WHERE id = ?",
            (task_id,)
        ).fetchone()

        if task is None:
            return jsonify({"error": "Task not found"}), 404

        return jsonify(dict(task)), 200

    @app.route("/tasks", methods=["POST"])
    def create_task():
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({"error": "JSON object required"}), 400

        title = data.get("title")
        description = data.get("description", "")

        if not isinstance(title, str) or not title.strip():
            return jsonify({"error": "Title is required"}), 400

        if not isinstance(description, str):
            return jsonify({"error": "Invalid description"}), 400

        db = get_db()
        cursor = db.execute(
            "INSERT INTO tasks (title, description) VALUES (?, ?)",
            (title.strip(), description)
        )
        db.commit()

        return jsonify({
            "id": cursor.lastrowid,
            "title": title.strip(),
            "description": description,
            "completed": 0
        }), 201

    @app.route("/tasks/<int:task_id>", methods=["PUT"])
    def update_task(task_id):
        data = request.get_json(silent=True)

        if not isinstance(data, dict) or not data:
            return jsonify({"error": "JSON data required"}), 400

        db = get_db()

        task = db.execute(
            "SELECT * FROM tasks WHERE id = ?",
            (task_id,)
        ).fetchone()

        if task is None:
            return jsonify({"error": "Task not found"}), 404

        updates = {}

        if "title" in data:
            if not isinstance(data["title"], str) or not data["title"].strip():
                return jsonify({"error": "Invalid title"}), 400
            updates["title"] = data["title"].strip()

        if "description" in data:
            if not isinstance(data["description"], str):
                return jsonify({"error": "Invalid description"}), 400
            updates["description"] = data["description"]

        if "completed" in data:
            if type(data["completed"]) is not bool:
                return jsonify({"error": "Invalid completed status"}), 400
            updates["completed"] = int(data["completed"])

        if not updates:
            return jsonify({"error": "No valid fields provided"}), 400

        fields = ", ".join(f"{key} = ?" for key in updates)
        values = list(updates.values()) + [task_id]

        db.execute(
            f"UPDATE tasks SET {fields} WHERE id = ?",
            values
        )
        db.commit()

        updated_task = db.execute(
            "SELECT * FROM tasks WHERE id = ?",
            (task_id,)
        ).fetchone()

        return jsonify(dict(updated_task)), 200

    @app.route("/tasks/<int:task_id>", methods=["DELETE"])
    def delete_task(task_id):
        db = get_db()

        cursor = db.execute(
            "DELETE FROM tasks WHERE id = ?",
            (task_id,)
        )
        db.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Task not found"}), 404

        return "", 204

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=False)
