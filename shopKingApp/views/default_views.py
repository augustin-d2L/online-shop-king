from django.shortcuts import render
from django.views.generic import ListView, DetailView
from django.views.generic.base import View
from django.utils import timezone
from shopKingApp.models import Category, ProductVariant, Product, Discount, AttributeValue
from django.db.models import Count, Prefetch, Min, Q

class IndexView(View):
    template_name = "shopKingApp/index.html"

    def get(self, request):
        return render(request, self.template_name, {"product_count": Product.objects.count()})

def promo_products():
        now = timezone.now()
        active = Discount.objects.filter(start_date__lte=now, end_date__gte=now)
        return Product.objects.filter(Q(variants__discounts__in=active) | Q(categories__discounts__in=active)).values("pk")

class ShopView(ListView):
    model = Product
    template_name = "shopKingApp/boutique.html"
    context_object_name = "products"
    paginate_by = 16
    ordering = ["name"]   
    def get_queryset(self):
        get = self.request.GET
        query = super().get_queryset().filter(name__icontains=get.get("q", "").strip())

        filter = get.get("filter", "")
        if filter == "promo":
            query = query.filter(pk__in=promo_products())
        elif filter.isdigit():
            query = query.filter(categories__pk=filter)

        sort = get.get("sort")
        if sort in ("price_asc", "price_desc"):
            query = query.annotate(min_price=Min("variants__price")).order_by("-min_price" if sort == "price_desc" else "min_price" )
        return query

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = (Category.objects.annotate(product_count=Count("products")).order_by("name"))
        context["total_products"] = Product.objects.count()
        context["current_filter"] = self.request.GET.get("filter", "")
        context["current_q"] = self.request.GET.get("q", "").strip()
        context["current_sort"] = self.request.GET.get("sort", "")
        context["promo_count"] = Product.objects.filter(pk__in=promo_products()).count()
        return context
    
class ProductView(DetailView):
    model = Product
    template_name = "shopKingApp/product.html"
    context_object_name = "product"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        product = self.object

        values_of_this_product = AttributeValue.objects.filter(
            variants__product=product
        ).distinct()
        context["attributes"] = product.attributes.prefetch_related(
            Prefetch("values", queryset=values_of_this_product, to_attr="available_values")
        )

        variants = product.variants.prefetch_related("attribute_values")
        context["variants_data"] = [
            {
                "id": variant.pk,
                "price": str(variant.price),
                "best_price": str(variant.best_price),
                "stock": variant.stock_quantity,
                "values": {
                    str(value.attribute_id): value.pk
                    for value in variant.attribute_values.all()
                },
            }
            for variant in variants
        ]
        return context