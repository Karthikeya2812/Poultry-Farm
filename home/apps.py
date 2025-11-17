from django.apps import AppConfig


class HomeConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'home'

    def ready(self):
        # Import and initialize the ML model
        try:
            from .ml_model import load_model
            load_model()
        except Exception as e:
            print(f"Warning: Could not initialize ML model: {e}")
            pass