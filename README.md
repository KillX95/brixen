# BRIXEN AI Assistant

**MarianINC** — Assistant IA personnel de type Jarvis.

## Installation

```bash
cd Brixen
pip install -r requirements.txt
python app.py
```

Ou double-cliquez sur `start.bat`.

## Configuration

Éditez `config.py` pour :
- **AI_PROVIDER** : `ollama` (recommandé, local), `openai`, ou `local`
- **OLLAMA_MODEL** : modèle Ollama (défaut : `llava` pour vision)
- **OPENAI_API_KEY** : clé API OpenAI si besoin

## Fonctionnalités

| Fonction | Description |
|----------|-------------|
| 💬 Chat | Conversation textuelle avec l'IA |
| 🎤 Voix | Commande vocale (Web Speech API) |
| 🔊 TTS | Réponses vocales automatiques |
| 🔍 Recherche | Recherche web intégrée |
| 🖼️ Images | Envoi et analyse d'images |
| 📁 Fichiers | Création, lecture, modification, suppression |
| 🌐 Web | Recherche et navigation |

## Raccourcis clavier

- **Entrée** : Envoyer le message
- **Maj+Entrée** : Nouvelle ligne
- **Glisser-déposer** : Envoyer une image

## Stack

- **Backend** : Python, Flask
- **Frontend** : HTML5, CSS3, JavaScript vanilla
- **Design** : Interface futuriste cyan/noir
