from django.contrib import admin
from modeltranslation.admin import TranslationAdmin
from ..models import Product, ProductVariant


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    fields = ['sku', 'price', 'stock_quantity']
    extra = 0
    min_num = 1
    validate_min = True


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']
    inlines = [ProductVariantInline]