from urllib.parse import urlencode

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
        categories = Category.objects.annotate(product_count=Count("products")).filter(product_count__gt=0)
        recent_products = list(Product.objects.order_by("-created_at")[:4])
        # Les deux catégories les plus fournies, sans répéter les nouveautés déjà affichées
        featured_categories = []
        for category in categories.order_by("-product_count", "name")[:2]:
            products = category.products.exclude(pk__in=[p.pk for p in recent_products])[:4]
            if products:
                featured_categories.append({"category": category, "products": products})

        return render(request, self.template_name, {
            "categories": categories,
            "latest_product": recent_products[0] if recent_products else None,
            "recent_products": recent_products,
            "featured_categories": featured_categories,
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
    SORTS = ("price_asc", "price_desc")

    def get_filters(self):
        """Lit et valide les paramètres de l'URL : q, categorie, promo et sort (combinables)."""
        get = self.request.GET
        categorie = get.get("categorie", "")
        sort = get.get("sort", "")
        return {
            "q": get.get("q", "").strip(),
            "categorie": categorie if categorie.isdigit() else "",
            "promo": "1" if get.get("promo") == "1" else "",
            "sort": sort if sort in self.SORTS else "",
        }

    def build_url(self, **changes):
        """Construit l'URL de la boutique avec les filtres actuels, modifiés par `changes` (valeur vide = retiré)."""
        params = {**self.get_filters(), **changes}
        return "?" + urlencode({key: value for key, value in params.items() if value})

    def get_queryset(self):
        filters = self.get_filters()
        query = super().get_queryset().filter(name__icontains=filters["q"])

        if filters["categorie"]:
            query = query.filter(categories__pk=filters["categorie"])
        if filters["promo"]:
            query = query.filter(pk__in=promo_products())

        if filters["sort"]:
            query = query.annotate(min_price=Min("variants__price")).order_by("-min_price" if filters["sort"] == "price_desc" else "min_price")
        return query

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        filters = self.get_filters()

        categories = list(Category.objects.annotate(product_count=Count("products")).order_by("name"))
        for category in categories:
            category.is_active = str(category.pk) == filters["categorie"]
            category.filter_url = self.build_url(categorie="" if category.is_active else str(category.pk))
        context["categories"] = categories

        context["total_products"] = Product.objects.count()
        context["promo_count"] = Product.objects.filter(pk__in=promo_products()).count()
        context["current_q"] = filters["q"]
        context["current_categorie"] = filters["categorie"]
        context["current_promo"] = filters["promo"]
        context["current_sort"] = filters["sort"]

        context["all_url"] = self.build_url(categorie="", promo="")
        context["promo_url"] = self.build_url(promo="" if filters["promo"] else "1")
        context["sort_url"] = self.build_url(sort="price_asc" if filters["sort"] == "price_desc" else "price_desc")
        context["clear_q_url"] = self.build_url(q="")

        context["query_params"] = self.build_url()[1:]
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