from django.views import View
from django.shortcuts import render, get_object_or_404
from ..models import Product, ProductVariant

#utilisateur doit être authentifié pour pouvoir ajouter
class AddToCartView(View):
    template_name="shopKingApp/panier.html"

    def post(self, request, pk):
        #attention transaction

        #chercher si y'a un panier
        #chercher si y'a un orderline avec variante

        #remplir la orderline avec les infos
        variant_id = request.POST.get("variant_id")

        product_variant = get_object_or_404(ProductVariant, pk=variant_id)
        product = get_object_or_404(Product, pk=pk)

        print(product_variant)
        return render(request, self.template_name, {"var": product})


class CartView(View):
    template_name="shopKingApp/panier.html"

    def get(self, request):
        return render(request, self.template_name)