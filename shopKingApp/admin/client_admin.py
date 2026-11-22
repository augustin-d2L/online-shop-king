from django.contrib import admin
from django.db.models import Count
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from ..models import Client

@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'city', 'country', 'view_orders_link')
    list_filter = ('country', 'city')
    search_fields = ('name', 'email', 'city', 'postal_code')

    @admin.display(description=_("Commandes"))
    def view_orders_link(self, obj):
        count = obj.orders.count()
        if not count:
            return _("aucune commande liée")
        url = (reverse('admin:shopKingApp_order_changelist') + f'?client__id__exact={obj.pk}')
        return format_html('<a href="{}">{} ({})</a>', url, _("Voir les commandes"), count)