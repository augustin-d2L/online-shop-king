from django.shortcuts import render
from django.views.generic import ListView, DetailView, TemplateView
from django.views.generic.base import View
from django.utils import timezone
from django.utils.formats import number_format
from shopKingApp.models import Category, Product, Discount, AttributeValue, ProductImage
from django.db.models import Count, Prefetch, Min, Q

class IndexView(View):
    template_name = "shopKingApp/index.html"

    def get(self, request):
        return render(request, self.template_name, {
            "product_count": Product.objects.count(),
            "categories": Category.objects.annotate(product_count=Count("products")).filter(product_count__gt=0),
            "recent_products": Product.objects.order_by("-created_at")[:4],
            "promo_products": Product.objects.filter(pk__in=promo_products())[:4],
        })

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

        params = self.request.GET.copy()
        params.pop("page", None)
        context["query_params"] = params.urlencode()
        page = context["page_obj"]
        context["page_range"] = page.paginator.get_elided_page_range(page.number, on_each_side=2, on_ends=1)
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
                "price_display": number_format(variant.price, decimal_pos=2, force_grouping=True),
                "best_price_display": number_format(variant.best_price, decimal_pos=2, force_grouping=True),
                "stock": variant.stock_quantity,
                "values": {
                    str(value.attribute_id): value.pk
                    for value in variant.attribute_values.all()
                },
            }
            for variant in variants
        ]

        images = list(
            ProductImage.objects.filter(
                Q(variants__product=product) | Q(pk=product.display_image_id)
            ).distinct().order_by("order", "pk")
        )
        if product.display_image_id:
            images.sort(key=lambda image: image.pk != product.display_image_id)
        context["product_images"] = images

        return context


class AboutView(TemplateView):
    template_name = "shopKingApp/about.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["product_count"] = Product.objects.count()
        context["category_count"] = Category.objects.count()
        return context