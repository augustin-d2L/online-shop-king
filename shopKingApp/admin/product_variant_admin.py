from typing import Any
from django.contrib import admin
from django.db.models.query import QuerySet
from ..models import ProductVariant


class InStockFilter(admin.SimpleListFilter):
    title = "disponibilité"
    parameter_name = "en_stock"

    def lookups(self, request, model_admin):
        return [("oui", "En stock"), ("non", "Rupture de stock")]

    def queryset(self, request, queryset):
        if self.value() == "oui":
            return queryset.filter(stock_quantity__gt=0)
        if self.value() == "non":
            return queryset.filter(stock_quantity=0)
        return queryset


@admin.register(ProductVariant)# colonne si y'a encore du stock
class ProductVariantAdmin(admin.ModelAdmin):
    #=== page d'affichage ===
    list_display = ['sku', 'product', 'price', 'stock_quantity', 'is_in_stock']
    ordering = ['product', 'sku']
    search_fields = ['sku']
    list_filter = [InStockFilter]

    @admin.display(description="En stock", boolean=True, ordering="stock_quantity")
    def is_in_stock(self, obj):
        return obj.stock_quantity > 0

    #=== page de modification ===
    fieldsets = [
        ("Produit parent", {"fields": ["product"]}),
        ("Informations technique", {"fields": ["sku", ("price", "stock_quantity",), ]}),
        ("Images", {"fields": ["images"]})
        # TODO : mettre une preview des images actuelles avec bouton delete
        # bouton qui permet de selectionner une autre image
        # bouton pour ajouter une image a cette variante
    ]

    #=== page d'ajout ===
    add_fieldsets = [
        ("Produit parent", {"fields": ["product"]}),
        ("Informations technique", {"fields": ["sku", ("price", "stock_quantity",), ]}),
        ("Images", {"fields": ["images"]})
    ]

    #=== choix entre ajout et modification
    def get_fieldsets(self, request, obj=None):
        if obj is None:
            return self.add_fieldsets
        return super().get_fieldsets(request, obj)

    def get_readonly_fields(self, request, obj=None):
        if obj is None:
            return []
        return super().get_readonly_fields(request, obj)
    
    #=== fonctions pour la suppression ===
    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.is_last_variant():
            return False
        return super().has_delete_permission(request, obj)

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        return actions