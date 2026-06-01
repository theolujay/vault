import os
from pathlib import Path


def get_env(name, default=None):
    value = os.environ.get(name)
    if value is not None:
        return value

    secret_path = Path(f"/run/secrets/{name.lower()}")
    if secret_path.is_file():
        return secret_path.read_text().strip()

    return default
