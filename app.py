"""CoachAI application entry point.

Loads environment variables from .env file and creates the Flask application
using the application factory pattern.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file first
load_dotenv()

from backend.app import create_app

app = create_app()

if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host=host, port=port, debug=debug)
