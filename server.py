
import json
import sqlite3
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

DB_NAME = "jarvis_memory.db"

import subprocess

APPROVED_APPS = {
    "safari": "Safari",
    "calculator": "Calculator",
    "notes": "Notes",
    "calendar": "Calendar",
    "music": "Music",
    "messages": "Messages",
    "finder": "Finder",
    "visual studio code": "Visual Studio Code"
}


def open_application(app_name):
    app_name = app_name.strip()

    if not app_name:
        return False

    try:
        subprocess.run(
            ["open", "-a", app_name],
            check=True
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False

def search_files(search_term):
    search_term = search_term.lower().strip()

    if not search_term:
        return []

    desktop = os.path.expanduser("~/Desktop")
    results = []

    for root, dirs, files in os.walk(desktop):
        dirs[:] = [d for d in dirs if not d.startswith(".")]

        for filename in files:
            if search_term in filename.lower():
                results.append(os.path.join(root, filename))

            if len(results) >= 20:
                return results

    return results


    app = APPROVED_APPS.get(app_name.lower().strip())

    if not app:
        return False

    subprocess.Popen(["open", "-a", app])
    return True

def get_memories():
    conn = sqlite3.connect(DB_NAME)
    rows = conn.execute(
        "SELECT id, category, information FROM memories ORDER BY id"
    ).fetchall()
    conn.close()

    return [
        {"id": row[0], "category": row[1], "information": row[2]}
        for row in rows
    ]

def save_memory(category, information):
    conn = sqlite3.connect(DB_NAME)
    conn.execute(
        "INSERT INTO memories (category, information) VALUES (?, ?)",
        (category, information)
    )
    conn.commit()
    conn.close()

class JarvisHandler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "http://localhost:8000")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_json({})

    def do_GET(self):
        if self.path == "/memories":
            self.send_json(get_memories())
        else:
            self.send_json({"error": "Not found"}, 404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length))

        if self.path == "/remember":
            category = str(data.get("category", "General")).strip()
            information = str(data.get("information", "")).strip()

            if not information:
                self.send_json({"error": "Information is required"}, 400)
                return

            save_memory(category, information)
            self.send_json({"success": True})

        elif self.path == "/forget":
            memory_id = data.get("id")

            if not isinstance(memory_id, int):
                self.send_json({"error": "A valid memory ID is required"}, 400)
                return

            conn = sqlite3.connect(DB_NAME)
            cursor = conn.execute(
                "DELETE FROM memories WHERE id = ?",
                (memory_id,)
            )

            self.send_json({"success": deleted > 0})

        elif self.path == "/open-app":
            app_name = str(data.get("app", "")).strip()

            if open_application(app_name):
                self.send_json({
                    "success": True,
                    "message": app_name + " opened successfully."
                })
            else:
                self.send_json({
                    "success": False,
                    "error": "That application is not approved."
                }, 400)

        elif self.path == "/search-files":
            search_term = str(data.get("term", "")).strip()
            results = search_files(search_term)

            self.send_json({
                "success": True,
                "results": results
            })

        else:
            self.send_json({"error": "Not found"}, 404)

print("JARVIS memory server running at http://localhost:8765")
HTTPServer(("127.0.0.1", 8765), JarvisHandler).serve_forever()
