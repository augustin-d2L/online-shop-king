from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin
from django.urls import reverse
from django.utils.html import format_html

from ..models import Category
from ..admin_forms import CategoryAdminForm


@admin.register(Category)
class CategoryAdmin(SimpleHistoryAdmin):
    form = CategoryAdminForm
    list_display = ['name', 'image_preview','view_products_link']
    search_fields = ["name"]
    fields = ('name', 'image_preview_large', 'image')
    readonly_fields = ('image_preview_large',)

    def get_deleted_objects(self, objs, request):
        deleted, counts, perms_needed, protected = super().get_deleted_objects(objs, request)
        for category in objs:
            for product in category.products.all():
                url = reverse('admin:shopKingApp_product_change', args=[product.pk])
                protected.append(format_html(
                    'Catégorie « {} » : produit <a href="{}">{}</a>',
                    category.name, url, product.name,
                ))
        return deleted, counts, perms_needed, protected

    @admin.display(description="Image")
    def image_preview(self, obj):
        if not obj.image:
            return "-"
        return format_html(
            '<img src="{}" style="max-width:200px" />', obj.image.url
        )

    @admin.display(description="Image actuelle")
    def image_preview_large(self, obj):
        if obj and obj.pk:
            return format_html(
                '<img src="{}" style="max-width:250px;max-height:250px;'
                'border-radius:8px;" />',
                obj.image.url,
        )
        return "-"

    @admin.display(description="Nombre de produits")
    def products_count(self, obj):
        return obj.products.count()

    @admin.display(description="Produits")
    def view_products_link(self, obj):
        count = obj.products.count()
        if not count:
            return "aucun produit lié"
        url = (
            reverse('admin:shopKingApp_product_changelist')
            + f'?categories__id__exact={obj.pk}'
        )
        return format_html('<a href="{}">{} ({})</a>', url, "Voir les produits", count)