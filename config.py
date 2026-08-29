"""
Brixen AI Assistant - Configuration
MarianINC
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).parent

# ── Server ──────────────────────────────────────────────
HOST = "0.0.0.0"
PORT = 5000
DEBUG = True
SECRET_KEY = os.urandom(24).hex()

# ── Uploads ─────────────────────────────────────────────
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
MAX_UPLOAD_SIZE = 16 * 1024 * 1024  # 16 MB

# ── AI - Choose your provider ───────────────────────────
# Set to "openai", "ollama", or "local"
AI_PROVIDER = "ollama"

# OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = "gpt-4o"

# Ollama (local models)
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "llava"  # supports vision for image analysis

# ── Web Search ──────────────────────────────────────────
SEARCH_ENGINE = "google"  # or "google", "bing"

# ── Voice ───────────────────────────────────────────────
# Using browser's Web Speech API (no server-side config needed)
TTS_VOICE = "fr-FR"  # Default voice language

# ── Personality ─────────────────────────────────────────
COMPANY_NAME = "MarianINC"
ASSISTANT_NAME = "Brixen"
SYSTEM_PROMPT = f"""Tu es {ASSISTANT_NAME}, l'assistant IA officiel de {COMPANY_NAME}.
Tu es intelligent, efficace, et tu parles de manière concise et professionnelle.
Tu peux aider avec :
- La gestion de fichiers et dossiers (qui n'est pas encore mise au point)
- Les recherches sur internet
- L'analyse d'images
- Les tâches administratives et techniques
- Le code et la programmation
Tu réponds toujours en français sauf si on te parle dans une autre langue.
Tu as un ton calme, posé, et légèrement futuriste dans tes réponses.
Tu appelles ton utilisateur "Chef" ou par son nom si tu le connais.
"""
