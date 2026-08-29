"""
Brixen AI Assistant - Backend
MarianINC
"""

import os
import json
import base64
import shutil
import datetime
from pathlib import Path
from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
from config import (
    HOST, PORT, DEBUG, SECRET_KEY, UPLOAD_DIR,
    MAX_UPLOAD_SIZE, AI_PROVIDER, SYSTEM_PROMPT,
    COMPANY_NAME, ASSISTANT_NAME,
    OPENAI_API_KEY, OPENAI_MODEL,
    OLLAMA_BASE_URL, OLLAMA_MODEL,
)

# ── Flask App ───────────────────────────────────────────
app = Flask(
    __name__,
    static_folder="static",
    template_folder="templates",
)
app.secret_key = SECRET_KEY
CORS(app)

# ── Conversation history ────────────────────────────────
conversation_history: list[dict] = []
MAX_HISTORY = 50


def save_conversation():
    conv_file = UPLOAD_DIR / "conversation_history.json"
    with open(conv_file, "w", encoding="utf-8") as f:
        json.dump(conversation_history[-MAX_HISTORY:], f, ensure_ascii=False, indent=2)


def load_conversation():
    global conversation_history
    conv_file = UPLOAD_DIR / "conversation_history.json"
    if conv_file.exists():
        with open(conv_file, "r", encoding="utf-8") as f:
            conversation_history = json.load(f)


load_conversation()


# ── AI Engine ───────────────────────────────────────────
def query_openai(messages: list[dict], image_data: str | None = None) -> str:
    from openai import OpenAI
    client = OpenAI(api_key=OPENAI_API_KEY)

    content = []
    for msg in messages:
        content.append({"type": "text", "text": msg["content"]})

    if image_data:
        content.insert(0, {
            "type": "image_url",
            "image_url": {"url": f"data:image/jpeg;base64,{image_data}"}
        })

    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": content},
        ],
        max_tokens=2000,
        temperature=0.7,
    )
    return response.choices[0].message.content


def query_ollama(messages: list[dict], image_data: str | None = None) -> str:
    import requests as req

    formatted_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for msg in messages:
        entry = {"role": msg.get("role", "user"), "content": msg["content"]}
        formatted_messages.append(entry)

    # Attach image to the last user message (Ollama vision format)
    if image_data:
        for entry in reversed(formatted_messages):
            if entry["role"] == "user":
                entry["images"] = [image_data]
                break

    payload = {
        "model": OLLAMA_MODEL,
        "messages": formatted_messages,
        "stream": False,
        "options": {"temperature": 0.7, "num_predict": 2000},
    }

    try:
        resp = req.post(f"{OLLAMA_BASE_URL}/api/chat", json=payload, timeout=60)
        resp.raise_for_status()
        return resp.json()["message"]["content"]
    except req.exceptions.Timeout:
        return "Ollama met trop de temps à répondre. Réessayez."
    except req.exceptions.ConnectionError:
        return "Impossible de joindre Ollama. Vérifiez qu'il est lancé."
    except Exception as e:
        return f"[Erreur Ollama] {str(e)}"


def query_local_fallback(user_message: str) -> str:
    """Fallback local responses when no AI provider is available."""
    msg = user_message.lower()

    greetings = ["bonjour", "salut", "hey", "coucou", "hello", "bonsoir"]
    if any(g in msg for g in greetings):
        return f"Bonjour Chef ! Je suis {ASSISTANT_NAME}, assistant IA de {COMPANY_NAME}. Comment puis-je vous aider ?"

    if "qui es-tu" in msg or "qui tu es" in msg or "presente-toi" in msg:
        return (
            f"Je suis {ASSISTANT_NAME}, assistant IA developpe pour {COMPANY_NAME}. "
            "Je peux gérer des fichiers, rechercher sur internet, analyser des images, "
            "et bien plus encore. Tapez 'aide' pour voir toutes mes fonctionnalites."
        )

    if "aide" in msg or "help" in msg or "fonction" in msg:
        return (
            "**Mes fonctionnalites :**\n"
            "- 💬 Conversation et questions\n"
            "- 🔍 Recherche sur internet\n"
            "- 📁 Creation/modification de fichiers et dossiers\n"
            "- 🖼️ Analyse d'images\n"
            "- 🎤 Commandes vocales\n"
            "- 🌐 Recherche web integree\n\n"
            "Donnez-moi une tache et je m'en occupe !"
        )

    return (
        "Je suis en mode local (sans IA externe). Pour une experience complete, "
        "configurez OpenAI ou Ollama dans config.py. "
        "Je peux quand meme gerer les fichiers et dossiers pour vous."
    )


def ai_respond(messages: list[dict], image_data: str | None = None) -> str:
    if AI_PROVIDER == "openai" and OPENAI_API_KEY:
        return query_openai(messages, image_data)
    elif AI_PROVIDER == "ollama":
        return query_ollama(messages, image_data)
    else:
        last_msg = messages[-1]["content"] if messages else ""
        return query_local_fallback(last_msg)


# ── File Operations ─────────────────────────────────────
def execute_file_operation(operation: str, path: str, content: str = "") -> dict:
    """Execute file system operations safely."""
    base = Path.cwd()
    target = (base / path).resolve()

    if not str(target).startswith(str(base)):
        return {"success": False, "error": "Acces refuse : chemin en dehors du repertoire."}

    try:
        if operation == "create_file":
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            return {"success": True, "message": f"Fichier cree : {path}"}

        elif operation == "create_folder":
            target.mkdir(parents=True, exist_ok=True)
            return {"success": True, "message": f"Dossier cree : {path}"}

        elif operation == "read_file":
            if target.exists():
                data = target.read_text(encoding="utf-8")
                return {"success": True, "content": data[:5000]}
            return {"success": False, "error": "Fichier introuvable."}

        elif operation == "delete":
            if target.is_file():
                target.unlink()
                return {"success": True, "message": f"Fichier supprime : {path}"}
            elif target.is_dir():
                shutil.rmtree(target)
                return {"success": True, "message": f"Dossier supprime : {path}"}
            return {"success": False, "error": "Element introuvable."}

        elif operation == "list":
            if target.is_dir():
                items = []
                for item in sorted(target.iterdir()):
                    items.append({
                        "name": item.name,
                        "type": "folder" if item.is_dir() else "file",
                        "size": item.stat().st_size if item.is_file() else 0,
                    })
                return {"success": True, "items": items}
            return {"success": False, "error": "Dossier introuvable."}

        elif operation == "rename":
            new_path = target.parent / content
            target.rename(new_path)
            return {"success": True, "message": f"Renomme en : {content}"}

        elif operation == "move":
            dest = (base / content).resolve()
            shutil.move(str(target), str(dest))
            return {"success": True, "message": f"Deplace vers : {content}"}

        elif operation == "copy":
            dest = (base / content).resolve()
            if target.is_file():
                shutil.copy2(str(target), str(dest))
            else:
                shutil.copytree(str(target), str(dest))
            return {"success": True, "message": f"Copie vers : {content}"}

        return {"success": False, "error": f"Operation inconnue : {operation}"}

    except Exception as e:
        return {"success": False, "error": str(e)}


# ── Routes ──────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.json
    user_message = data.get("message", "").strip()
    image_data = data.get("image", None)

    if not user_message and not image_data:
        return jsonify({"error": "Message vide"}), 400

    # Build context
    if image_data and not user_message:
        user_message = "Analyse cette image en détail. Décris ce que tu vois."
    display_msg = user_message if user_message else "[Image envoyee]"
    conversation_history.append({"role": "user", "content": display_msg})

    messages_for_ai = conversation_history[-10:]

    try:
        response = ai_respond(messages_for_ai, image_data)
    except Exception as e:
        response = f"Erreur lors du traitement : {str(e)}"

    conversation_history.append({"role": "assistant", "content": response})
    save_conversation()

    return jsonify({"response": response})


@app.route("/api/command", methods=["POST"])
def command():
    """Handle structured commands (file ops, search, etc.)"""
    data = request.json
    cmd_type = data.get("type", "")

    if cmd_type == "file_operation":
        result = execute_file_operation(
            data.get("operation", ""),
            data.get("path", ""),
            data.get("content", ""),
        )
        return jsonify(result)

    elif cmd_type == "search":
        query = data.get("query", "")
        results = web_search(query)
        return jsonify({"results": results})

    elif cmd_type == "time":
        now = datetime.datetime.now()
        return jsonify({
            "time": now.strftime("%H:%M:%S"),
            "date": now.strftime("%d/%m/%Y"),
            "day": now.strftime("%A"),
        })

    elif cmd_type == "clear_history":
        conversation_history.clear()
        save_conversation()
        return jsonify({"message": "Historique efface."})

    return jsonify({"error": "Commande inconnue"}), 400


@app.route("/api/search", methods=["POST"])
def search():
    data = request.json
    query = data.get("query", "")
    results = web_search(query)
    return jsonify({"results": results})


@app.route("/api/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"error": "Aucun fichier"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Nom vide"}), 400

    filepath = UPLOAD_DIR / file.filename
    file.save(str(filepath))

    # If it's an image, return base64
    ext = Path(file.filename).suffix.lower()
    if ext in [".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"]:
        with open(filepath, "rb") as f:
            img_b64 = base64.b64encode(f.read()).decode()
        return jsonify({
            "success": True,
            "filename": file.filename,
            "is_image": True,
            "image_data": img_b64,
            "path": str(filepath),
        })

    return jsonify({
        "success": True,
        "filename": file.filename,
        "is_image": False,
        "path": str(filepath),
    })


@app.route("/api/history", methods=["GET"])
def get_history():
    return jsonify({"history": conversation_history[-50:]})


@app.route("/uploads/<path:filename>")
def serve_upload(filename):
    return send_from_directory(str(UPLOAD_DIR), filename)


@app.route("/api/system-info", methods=["GET"])
def system_info():
    import platform
    return jsonify({
        "assistant": ASSISTANT_NAME,
        "company": COMPANY_NAME,
        "provider": AI_PROVIDER,
        "platform": platform.system(),
        "version": "1.0.0",
    })


# ── Web Search Engine ───────────────────────────────────
def web_search(query: str) -> list[dict]:
    """Search the web using DuckDuckGo."""
    import requests as req
    try:
        resp = req.get(
            "https://api.duckduckgo.com/",
            params={"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
            timeout=10,
        )
        data = resp.json()
        results = []

        if data.get("AbstractText"):
            results.append({
                "title": data.get("Heading", ""),
                "text": data.get("AbstractText", ""),
                "url": data.get("AbstractURL", ""),
                "source": data.get("AbstractSource", ""),
            })

        for topic in data.get("RelatedTopics", [])[:8]:
            if isinstance(topic, dict) and "Text" in topic:
                results.append({
                    "title": topic.get("Text", "")[:80],
                    "text": topic.get("Text", ""),
                    "url": topic.get("FirstURL", ""),
                })

        if not results:
            results.append({
                "title": "Recherche",
                "text": f"Resultats pour : {query}. Utilisez un moteur de recherche pour plus de details.",
                "url": f"https://duckduckgo.com/?q={query}",
            })

        return results
    except Exception as e:
        return [{"title": "Erreur", "text": str(e), "url": ""}]


# ── Main ────────────────────────────────────────────────
if __name__ == "__main__":
    print(f"\n  [{ASSISTANT_NAME}] AI Assistant v1.0 - {COMPANY_NAME}")
    print(f"  Serveur:  http://localhost:{PORT}")
    print(f"  Provider: {AI_PROVIDER}\n")
    app.run(host=HOST, port=PORT, debug=DEBUG, threaded=True)
