from typing import Any
from django import forms
from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin
from django.contrib.admin.utils import flatten_fieldsets
from django.db.models.query import QuerySet
from django.utils.html import format_html_join, format_html
from django.utils.safestring import mark_safe
from django.urls import reverse

from ..models import ProductVariant, ProductImage

ATTRIBUTE_PREFIX = "attr_"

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

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.attribute_field_names = []

        # Les attributs viennent du produit parent : il faut donc une variante déjà enregistrée
        if not self.instance.pk:
            return

        for attribute in self.instance.product.attributes.all():
            name = f"{ATTRIBUTE_PREFIX}{attribute.pk}"
            self.fields[name] = forms.ModelChoiceField(
                queryset=attribute.values.all(),
                label=attribute.name,
                required=False,
                empty_label="— Aucune —",
                initial=self.instance.get_value_for(attribute),
            )
            self.attribute_field_names.append(name)

    def selected_attribute_values(self):
        return [
            self.cleaned_data[name]
            for name in self.attribute_field_names
            if self.cleaned_data.get(name)
        ]


@admin.register(ProductVariant)
class ProductVariantAdmin(SimpleHistoryAdmin):
    form = ProductVariantAdminForm
    #=== page d'affichage ===
    list_display = ['sku', 'product', 'price', 'stock_quantity', 'is_in_stock']
    list_editable = ['stock_quantity']
    ordering = ['product', 'sku']
    search_fields = ['sku', 'product__name']
    list_filter = [InStockFilter, 'product__categories']

    @admin.display(description="En stock", boolean=True, ordering="stock_quantity")
    def is_in_stock(self, obj):
        return obj.stock_quantity > 0

    #=== Pages d'ajout et de modification ===
    def get_fieldsets(self, request, obj=None):
        fieldsets = [
            ("Produit parent", {"fields": ["product"]}),
            ("Informations techniques", {"fields": ["sku", ("price", "stock_quantity")]}),
        ]

        if obj is None:
            fieldsets.append(("Attributs", {
                "fields": [],
                "description": "Enregistrez la variante pour choisir ses valeurs d'attributs.",
            }))
        else:
            attribute_fields = [f"{ATTRIBUTE_PREFIX}{a.pk}" for a in obj.product.attributes.all()]
            fieldsets.append(("Attributs", {
                "fields": attribute_fields,
                "description": "" if attribute_fields else "Le produit parent n'a aucun attribut.",
            }))

        fieldsets.append(("Images", {"fields": ["images", "new_images"]}))
        return fieldsets

    def get_form(self, request, obj=None, **kwargs):
        fields = flatten_fieldsets(self.get_fieldsets(request, obj))
        kwargs["fields"] = [f for f in fields if not f.startswith(ATTRIBUTE_PREFIX)]
        return super().get_form(request, obj, **kwargs)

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

        # Depuis la liste (list_editable), Django utilise un formulaire réduit qui ne
        # contient que stock_quantity : il n'y a ni attributs ni images à traiter.
        if not isinstance(form, ProductVariantAdminForm):
            return

        if change:
            form.instance.attribute_values.set(form.selected_attribute_values())

        new_files = form.cleaned_data.get("new_images", [])
        if new_files:
            images = [ProductImage.objects.create(image=file) for file in new_files]
            form.instance.images.add(*images)
    
    #=== fonctions pour la suppression ===
    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.is_last_variant():
            return False
        return super().has_delete_permission(request, obj)

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        return actions