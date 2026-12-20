"""Start MediGuide locally:  python run.py  →  http://127.0.0.1:5001"""

import os

from mediguide import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5001")), debug=os.getenv("FLASK_DEBUG") == "1")
