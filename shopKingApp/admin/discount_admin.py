from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin
from django.utils import timezone
from django.utils.html import format_html_join, format_html
from django.utils.safestring import mark_safe
from django.urls import reverse
from django import forms
from ..models import Discount


class DiscountAdminForm(forms.ModelForm):
    class Meta:
        model = Discount
        fields = "__all__"

    def clean(self):
        cleaned_data = super().clean()
        products = cleaned_data.get("discounted_products")
        categories = cleaned_data.get("discounted_categories")

        if products and categories:
            message = "Une remise s'applique soit à des produits, soit à des catégories, pas aux deux."
            self.add_error("discounted_products", message)
            self.add_error("discounted_categories", message)

        return cleaned_data


class CurrentDiscountFilter(admin.SimpleListFilter):
    title = "Promotion en cours"
    parameter_name = "en_cours"

    def lookups(self, request, model_admin):
        return [
            ("oui", "Oui"),
            ("non", "Non"),
        ]

    def queryset(self, request, queryset):
        today = timezone.localdate()
        if self.value() == "oui":
            return queryset.filter(start_date__lte=today, end_date__gte=today)
        if self.value() == "non":
            return queryset.exclude(start_date__lte=today, end_date__gte=today)
        return queryset
    

@admin.register(Discount)
class DiscountAdmin(SimpleHistoryAdmin):
    #=== page d'affichage ===
    list_display = ("name", "start_date", "end_date", "formatted_amount", "type_discount", "related_items", "is_current")
    ordering = ['name',]
    search_fields = ["name"]
    list_filter = [CurrentDiscountFilter]
    form = DiscountAdminForm

    @admin.display(description="En cours", boolean=True)
    def is_current(self, obj):
        today = timezone.now()
        return obj.start_date <= today

    @admin.display(description="Montant", ordering="amount")
    def formatted_amount(self, obj):
        if obj.type_discount == Discount.Type.AMOUNT:
            return f"{obj.amount} $"

        if obj.type_discount == Discount.Type.PERCENTAGE:
            return f"{obj.amount} %"

    @admin.display(description="Articles liés")
    def related_items(self, obj):
        if not obj.discounted_products.exists() and not obj.discounted_categories.exists():
            return "aucun article lié"
        
        if obj.discounted_products.exists():
            products = obj.discounted_products.all()
            products_link = format_html_join(
                mark_safe("<br>"),
                '<a href="{}">{}</a>',
                (
                    (
                        reverse("admin:shopKingApp_product_change", args=[p.pk]),
                        p.sku,
                    )
                    for p in products
                )
            )

            header = format_html("<p>{} variante(s) produit(s) liée(s) :</p>", products.count())

            return format_html("{}{}", header, products_link)

        
        if obj.discounted_categories.exists():
            categories = obj.discounted_categories.all()
            categories_link = format_html_join(
                mark_safe("<br>"),
                '<a href="{}">{}</a>',
                (
                    (
                        reverse("admin:shopKingApp_category_change", args=[c.pk]),
                        c.name,
                    )
                    for c in categories
                )
            )

            header = format_html("<p>{} catégorie(s) liée(s) :</p>", categories.count())

            return format_html("{}{}", header, categories_link)

    #=== page de modification ===
    fieldsets = [
        ("Nom et Durée", {"fields": ["name", ("start_date", "end_date",)]}),
        ("Valeur de la Remise", {"fields": [("amount", "type_discount",)]}),
        ("Produit(s) ou catégorie(s)", {"fields": [("discounted_products", "discounted_categories",)]})
    ]

    #=== page d'ajout ===
    add_fieldsets = [
        ("Nom et Durée", {"fields": ["name", ("start_date", "end_date",)]}),
        ("Valeur de la Remise", {"fields": [("amount", "type_discount",)]}),
        ("Produit(s) ou catégorie(s)", {"fields": [("discounted_products", "discounted_categories",)]})
    ]

    #=== choix entre ajout et modification ===
    def get_fieldsets(self, request, obj=None):
        if obj is None:
            return self.add_fieldsets
        return super().get_fieldsets(request, obj)

    def get_readonly_fields(self, request, obj=None):
        if obj is None:
            return []
        return super().get_readonly_fields(request, obj)