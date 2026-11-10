from django.contrib import admin
from django.utils import timezone
from ..models import Discount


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
class DiscountAdmin(admin.ModelAdmin):
    list_display = ("name", "start_date", "end_date", "formatted_amout", "type_discount", "related_items")
    ordering = ['name',]
    search_fields = ["name"]
    list_filter = [CurrentDiscountFilter]

    @admin.display(description="En cours", boolean=True)
    def is_current(self, obj):
        today = timezone.now()
        return obj.start_date <= obj.end_date

    def formatted_amout(self, obj):
        if obj.type_discount == Discount.Type.AMOUNT:
            return f"{obj.amount} $"

        if obj.type_discount == Discount.Type.PERCENTAGE:
            return f"{obj.amount} %"

    def related_items(self, obj):
        if not obj.discounted_products.exists() and not obj.discounted_categories.exists():
            return "aucun article lié"
        
        if obj.discounted_products.exists():
            products = obj.discounted_products.all()

        
        if obj.discounted_categories.exists():
            categories = obj.discounted_categories.all()