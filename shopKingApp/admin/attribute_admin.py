from django.contrib import admin
from django.db.models import Count
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from ..models import Attribute, AttributeValue


class AttributeValueInline(admin.TabularInline):
    model = AttributeValue
    extra = 1


@admin.register(Attribute)
class AttributeAdmin(admin.ModelAdmin):
    list_display = ('name', 'view_values_link')
    search_fields = ('name',)
    inlines = (AttributeValueInline,)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_values_count=Count('values'))

    @admin.display(description=_("Valeurs"), ordering='_values_count')
    def view_values_link(self, obj):
        count = obj._values_count
        if not count:
            return _("aucune valeur liée")
        url = (reverse('admin:shopKingApp_attributevalue_changelist') + f'?attribute__id__exact={obj.pk}')
        return format_html('<a href="{}">{} ({})</a>', url, _("Voir les valeurs"), count)


@admin.register(AttributeValue)
class AttributeValueAdmin(admin.ModelAdmin):
    list_display = ('value', 'attribute')
    list_filter = ('attribute',)
    search_fields = ('value', 'attribute__name')
    list_select_related = ('attribute',)
    autocomplete_fields = ('attribute',)