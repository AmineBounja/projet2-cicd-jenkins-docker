import os
from flask import Flask, jsonify, render_template, request


def create_app(test_config=None):
    """Application factory for the TaskFlow CI/CD Flask web app."""
    app = Flask(__name__)

    app.config["APP_VERSION"] = os.getenv("APP_VERSION", "1.0.0")
    app.config["APP_ENV"] = os.getenv("APP_ENV", "development")
    app.config["BUILD_NUMBER"] = os.getenv("BUILD_NUMBER", "local")
    app.config["TASKS"] = []
    app.config["NEXT_TASK_ID"] = 1

    if test_config:
        app.config.update(test_config)

    if not app.config.get("TESTING", False) and not app.config["TASKS"]:
        app.config["TASKS"] = [
            {"id": 1, "title": "Configurer le dépôt GitHub et le Jenkinsfile", "done": True},
            {"id": 2, "title": "Construire et publier l'image Docker sur Docker Hub", "done": False},
        ]
        app.config["NEXT_TASK_ID"] = 3

    @app.get("/")
    def index():
        return render_template(
            "index.html",
            app_version=app.config["APP_VERSION"],
            app_env=app.config["APP_ENV"],
            build_number=app.config["BUILD_NUMBER"],
        )

    @app.get("/health")
    def health():
        return (
            jsonify(
                {
                    "status": "ok",
                    "service": "flask-cicd-app",
                    "version": app.config["APP_VERSION"],
                    "environment": app.config["APP_ENV"],
                }
            ),
            200,
        )

    @app.get("/api/info")
    def info():
        return (
            jsonify(
                {
                    "app": "TaskFlow CI/CD",
                    "version": app.config["APP_VERSION"],
                    "environment": app.config["APP_ENV"],
                    "build": app.config["BUILD_NUMBER"],
                }
            ),
            200,
        )

    @app.get("/api/tasks")
    def list_tasks():
        tasks = app.config["TASKS"]
        return jsonify({"tasks": tasks, "count": len(tasks)}), 200

    @app.post("/api/tasks")
    def create_task():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "Corps JSON invalide"}), 400

        raw_title = payload.get("title")
        if not isinstance(raw_title, str):
            return jsonify({"error": "Le champ 'title' est requis"}), 400

        title = raw_title.strip()
        if not title:
            return jsonify({"error": "Le titre de la tâche ne peut pas être vide"}), 400
        if len(title) > 200:
            return jsonify({"error": "Le titre ne peut pas dépasser 200 caractères"}), 400

        task_id = app.config["NEXT_TASK_ID"]
        app.config["NEXT_TASK_ID"] += 1
        task = {"id": task_id, "title": title, "done": False}
        app.config["TASKS"].append(task)
        return jsonify(task), 201

    @app.patch("/api/tasks/<int:task_id>/toggle")
    def toggle_task(task_id):
        for task in app.config["TASKS"]:
            if task["id"] == task_id:
                task["done"] = not task["done"]
                return jsonify(task), 200
        return jsonify({"error": "Tâche introuvable"}), 404

    @app.delete("/api/tasks/<int:task_id>")
    def delete_task(task_id):
        tasks = app.config["TASKS"]
        for idx, task in enumerate(tasks):
            if task["id"] == task_id:
                tasks.pop(idx)
                return jsonify({"deleted": task_id}), 200
        return jsonify({"error": "Tâche introuvable"}), 404

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
