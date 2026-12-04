"""ASGI config for the distributed queue project."""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "queue_system.settings")

application = get_asgi_application()
