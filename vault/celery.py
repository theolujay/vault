import os
import warnings

from celery import Celery
from django.apps import apps

warnings.filterwarnings("ignore", category=UserWarning, module="pycparser")

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")

app = Celery("vault")

app.config_from_object("django.conf:settings", namespace="CELERY")

app.autodiscover_tasks(lambda: [n.name for n in apps.get_app_configs()])


