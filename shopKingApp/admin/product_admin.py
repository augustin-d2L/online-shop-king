from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin
from django.db.models import Sum
from django.urls import reverse
from django.utils.html import format_html
from ..models import Product, ProductVariant, Category, ProductImage
from ..admin_forms import ProductAdminForm


def thumbnail(product_image, size=80):
    if product_image and product_image.image:
        return format_html(
            '<img src="{}" style="max-width:{}px;max-height:{}px;border-radius:6px;" />',
            product_image.image.url, size, size,
        )
    return "-"


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    fields = ['sku', 'price', 'stock_quantity']
    extra = 0
    min_num = 1
    validate_min = True

class CategoryInline(admin.TabularInline):
    model = Category.products.through
    fields = ['category']
    extra = 0
    min_num = 1
    validate_min = True
    verbose_name = 'Catégorie'
    verbose_name_plural = 'Catégories'


@admin.register(Product)
class ProductAdmin(SimpleHistoryAdmin):
    form = ProductAdminForm
    list_display = ['image_thumbnail', 'name', 'stock']
    list_display_links = ['image_thumbnail', 'name']
    list_filter = ['categories']
    search_fields = ['name']
    readonly_fields = ['image_preview']
    inlines = [ProductVariantInline, CategoryInline]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(total_stock=Sum('variants__stock_quantity'))

    @admin.display(description="Stock", ordering="total_stock")
    def stock(self, obj):
        url = reverse('admin:shopKingApp_productvariant_changelist') + f'?product__id__exact={obj.pk}'
        return format_html('<a href="{}">{} — modifier</a>', url, obj.total_stock or 0)

    @admin.display(description="Image")
    def image_thumbnail(self, obj):
        return thumbnail(obj.display_image, 60)

    @admin.display(description="Image actuelle")
    def image_preview(self, obj):
        return thumbnail(obj.display_image, 250)

    def save_model(self, request, obj, form, change):
        upload = form.cleaned_data.get('image')
        old_id = obj.display_image_id if upload else None
        if upload:
            obj.display_image = ProductImage.objects.create(image=upload)
        super().save_model(request, obj, form, change)
        if old_id:
            # L'ancienne image n'est supprimée que si plus rien ne l'utilise (le signal efface le fichier)
            ProductImage.objects.filter(
                pk=old_id, variants__isnull=True, displayed_product__isnull=True
            ).delete()

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)

        for instance in instances:
            if isinstance(instance, ProductVariant):
                instance.image = form.instance.display_image

            instance.save()

        formset.save_m2m()

    def get_deleted_objects(self, objs, request):
        deleted, counts, perms_needed, protected = super().get_deleted_objects(objs, request)
        perms_needed.discard(ProductVariant._meta.verbose_name)
        return deleted, counts, perms_needed, protected


@admin.register(ProductImage)
class ProductImageAdmin(SimpleHistoryAdmin):
    list_display = ['image_thumbnail', '__str__', 'order']
    readonly_fields = ['image_preview']

    @admin.display(description="Image")
    def image_thumbnail(self, obj):
        return thumbnail(obj, 60)

    @admin.display(description="Image actuelle")
    def image_preview(self, obj):
        return thumbnail(obj, 250)
