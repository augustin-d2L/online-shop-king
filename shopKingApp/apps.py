from django.apps import AppConfig


class ShopkingappConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'shopKingApp'
    verbose_name = _('ShopKing')

    def ready(self):
        import demo_app.signals