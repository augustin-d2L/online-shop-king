from django.contrib import admin
from modeltranslation.admin import TranslationAdmin
from ..models import Product, ProductVariant, Category


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    fields = ['sku', 'price', 'stock_quantity']
    extra = 0
    min_num = 1
    validate_min = True

class CategoryInline(admin.TabularInline):
    model = Category.products.through
    fields = ['category']
    extra = 1
    verbose_name = 'Catégorie'
    verbose_name_plural = 'Catégories'


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']
    inlines = [ProductVariantInline, CategoryInline]