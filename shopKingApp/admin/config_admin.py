from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin
from django.db.models import Count
from django.urls import reverse
from django.utils.html import format_html

from ..models import Config

@admin.register(Config)
class ConfigAdmin(SimpleHistoryAdmin):
    list_display = ('key', 'value')
    search_fields = ('key', 'value')