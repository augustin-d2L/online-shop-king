from django.shortcuts import render
from django.views.generic import ListView
from django.views.generic.base import View

from shopKingApp.models import Category, Product


class IndexView(View):
    template_name = "shopKingApp/index.html"

    def get(self, request):
        return render(request, self.template_name, {"product_count": Product.objects.count()})


class ShopView(ListView):
    model = Category
    template_name = "shopKingApp/boutique.html"
    context_object_name = "categories"
