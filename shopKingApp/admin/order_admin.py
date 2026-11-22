from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html, format_html_join
from django.utils.translation import get_language, gettext_lazy as _
from django.db.models import Count

from ..models import Order, OrderLine


def compute_line_total(line):
    unit = line.price_with_discount if line.price_with_discount is not None else line.price
    return unit * line.quantity


class OrderLineInline(admin.TabularInline):
    model = OrderLine
    extra = 1
    fields = ('product_variant', 'quantity', 'price', 'price_with_discount', 'tax_tps', 'tax_tvq')
    raw_id_fields = ('product_variant',)


@admin.register(OrderLine)
class OrderLineAdmin(admin.ModelAdmin):
    list_display = ('order', 'product_variant', 'quantity', 'line_total')
    list_filter = ('order__status',)
    search_fields = ('order__id', 'product_variant__sku')
    list_select_related = ('order', 'product_variant')

    @admin.display(description=_("Total ligne"))
    def line_total(self, obj):
        return compute_line_total(obj)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'client', 'status', 'total_amount', 'order_date')
    list_filter = ('status', 'order_date')
    search_fields = ('id', 'client__name')
    list_select_related = ('client',)
    autocomplete_fields = ('client',)
    inlines = (OrderLineInline,)
    readonly_fields = ('total_amount',)

    def save_model(self, request, obj, form, change):
        if obj.total_amount is None:
            obj.total_amount = 0
        super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        order = form.instance
        order.total_amount = sum((compute_line_total(line) for line in order.order_lines.all()), 0)
        order.save(update_fields=['total_amount'])