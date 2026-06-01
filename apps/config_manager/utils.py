from apps.config_manager.models import Configuration


def get_config():
    return Configuration.get_config()
