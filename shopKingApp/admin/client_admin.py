from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin
from django.db.models import Count
from django.urls import reverse
from django.utils.html import format_html

from ..models import Client

@admin.register(Client)
class ClientAdmin(SimpleHistoryAdmin):
    list_display = ('username', 'email', 'city', 'country', 'view_orders_link')
    list_filter = ('country', 'city')
    search_fields = ('username', 'email', 'city', 'postal_code')

    @admin.display(description="Commandes")
    def view_orders_link(self, obj):
        count = obj.orders.count()
        if not count:
            return "aucune commande liée"
        url = (reverse('admin:shopKingApp_order_changelist') + f'?client__id__exact={obj.pk}')
        return format_html('<a href="{}">{} ({})</a>', url, "Voir les commandes", count)