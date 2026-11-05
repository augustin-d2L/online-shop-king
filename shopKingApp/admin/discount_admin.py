from django.contrib import admin
from ..models import Discount

@admin.register(Discount)
class DiscountAdmin(admin.ModelAdmin):
    list_display = ("name", "start_date", "end_date", "formatted_amout", "type_discount", "related_items")
    ordering = ['name',]
    search_fields = ["name"]

    def formatted_amout(self, obj):
        if obj.type_discount == Discount.Type.AMOUNT:
            return f"{obj.amount} $"

        if obj.type_discount == Discount.Type.PERCENTAGE:
            return f"{obj.amount} %"

    def related_items(self, obj):
        pass
        #TODO
        #if you know you know