from django.shortcuts import render
from django.views.generic import ListView, DetailView
from django.views.generic.base import View
from django.utils import timezone
from shopKingApp.models import Category, ProductVariant, Product, Discount
from django.db.models import Count

class IndexView(View):
    template_name = "shopKingApp/index.html"

    def get(self, request):
        return render(request, self.template_name, {"product_count": Product.objects.count()})


class ShopView(ListView):
    model = Product
    template_name = "shopKingApp/boutique.html"
    context_object_name = "products"
    paginate_by = 16
    ordering = ["name"]   

    def get_context_data(self, **kwargs):
        
        context = super().get_context_data(**kwargs)
        context["categories"] = (Category.objects.annotate(product_count=Count("products")).order_by("name"))
        context["total_products"] = Product.objects.count()
        context["current_filter"] = self.request.GET.get("filter", "")
        context["current_sort"] = self.request.GET.get("sort", "")
        return context
    
class ProductView(DetailView):
    model = Product
    template_name = "shopKingApp/product.html"
    context_object_name = "product"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return context