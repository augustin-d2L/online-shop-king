from django.apps import AppConfig


class ShopkingappConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'shopKingApp'

    def ready(self):
        import shopKingApp.signals