from django.apps import AppConfig


class ManttoConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'mantto'
    
    def ready(self):
        import mantto.signals