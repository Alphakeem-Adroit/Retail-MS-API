import sys
import os

# --- Required paths ---
PROJECT_ROOT = '/home/quicjtop/Retail-MS-API'
sys.path.insert(0, PROJECT_ROOT)

# --- Django settings module ---
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'retail_ms.settings')

# --- Activate virtual environment (optional but recommended) ---
VENV_PATH = '/home/quicjtop/Retail-MS-API/venv/bin/activate_this.py'
if os.path.exists(VENV_PATH):
    with open(VENV_PATH) as f:
        exec(f.read(), dict(__file__=VENV_PATH))

# --- Start WSGI application ---
from django.core.wsgi import get_wsgi_application  # noqa: E402
application = get_wsgi_application()
