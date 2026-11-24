from typing import Any
from django import forms
from django.contrib import admin
from django.db.models.query import QuerySet
from django.utils.html import format_html_join, format_html
from django.utils.safestring import mark_safe
from django.urls import reverse

from ..models import ProductVariant, ProductImage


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
    

class ImageChoiceField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        return format_html(
            '<img src="{}" style="max-height:120px; border-radius:6px; vertical-align:middle;">',
            obj.image.url,
        )
    

class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.ImageField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        if not data:
            return []
        if not isinstance(data, (list, tuple)):
            data = [data]
        single_file_clean = super().clean
        return [single_file_clean(file, initial) for file in data]


class ProductVariantAdminForm(forms.ModelForm):
    new_images = MultipleImageField(
        required=False,
        label="Ajouter des images",
    )

    class Meta:
        model = ProductVariant
        fields = "__all__"

    class Media:
        css = {"all": ["css/admin_variant_images.css"]}


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    form = ProductVariantAdminForm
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
        ("Informations technique", {"fields": ["sku", ("price", "stock_quantity",)]}),
        ("Images", {"fields": ["images", "new_images"]})
    ]

    #=== page d'ajout ===
    add_fieldsets = [
        ("Produit parent", {"fields": ["product"]}),
        ("Informations technique", {"fields": ["sku", ("price", "stock_quantity",)]}),
        ("Images", {"fields": ["images", "new_images"]})
    ]

    #=== - ===
    def formfield_for_manytomany(self, db_field, request, **kwargs):
        if db_field.name == "images":
            kwargs["widget"] = forms.CheckboxSelectMultiple
            kwargs["form_class"] = ImageChoiceField
        return super().formfield_for_manytomany(db_field, request, **kwargs)
    
    def formfield_for_dbfield(self, db_field, request, **kwargs):
        formfield = super().formfield_for_dbfield(db_field, request, **kwargs)
        if db_field.name == "images":
            formfield.widget.can_add_related = False 
        return formfield

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)  
        new_files = form.cleaned_data.get("new_images", [])
        if new_files:
            images = [ProductImage.objects.create(image=file) for file in new_files]
            form.instance.images.add(*images)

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