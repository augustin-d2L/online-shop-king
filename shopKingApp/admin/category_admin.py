from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html, format_html_join
from django.utils.translation import get_language, gettext_lazy as _
from django.db.models import Count

from ..models import Category
from ..admin_forms import CategoryAdminForm


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    form = CategoryAdminForm
    exclude = ['name']
    list_filter = ["name"]
    search_fields = ["name_fr", "name_en"]

    def get_list_display(self, request):
        lang = get_language()[:2]

        if lang == 'en':
            return [ 'name_fr','image_preview', 'products_count','view_products_link',]

        return  ['name_en', 'image_preview',  'products_count','view_products_link',]

    @admin.display(description="Image")
    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-width:200px" />', obj.image.url
            )
        return ""

    @admin.display(description=_("Nombre de produits"))
    def products_count(self, obj):
        return obj.products.count()

    @admin.display(description=_("Voir les produits"))
    def view_products_link(self, obj):
        url = (
            reverse('admin:shopKingApp_product_changelist')
            + f'?categories__id__exact={obj.pk}'
        )

        return format_html(
            '<a href="{}">{}</a>',
            url,
            _("Voir les produits")
        )