from django.views import View
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from ..models import Product, ProductVariant, Order, OrderLine, Config
from decimal import Decimal

class AddToCartView(LoginRequiredMixin, View):# TODO verifier une première fois les quantité
    template_name="shopKingApp/panier.html"#attention transaction TODO mettre les save a la fin
    #TODO rendre les quantité dynamique
    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        product_variant = get_object_or_404(ProductVariant, pk=request.POST.get("variant_id"))
        tps = Decimal(Config.objects.get(key="TAX0").value)
        tvq = Decimal(Config.objects.get(key="TAX1").value)
        print(tps, tvq)

        try:
            order = Order.objects.get(client=request.user, status=Order.Status.CART) 
        except Order.DoesNotExist:
            order = None  

        if order is not None:
            try:
                orderline = OrderLine.objects.get(order=order, product_variant=product_variant)
            except OrderLine.DoesNotExist:
                orderline = None

            if orderline is not None:
                orderline.quantity = orderline.quantity + 1
                orderline.price = product_variant.price * orderline.quantity
                orderline.price_with_discount = product_variant.best_price * orderline.quantity
                orderline.tax_tps = (orderline.price_with_discount * tps / 100).quantize(Decimal("0.01"))
                orderline.tax_tvq = (orderline.price_with_discount * tvq / 100).quantize(Decimal("0.01"))
                orderline.save()
            if orderline is None:
                orderline = OrderLine.objects.create(
                    order=order, 
                    product_variant=product_variant, 
                    quantity=1, 
                    price=product_variant.price, 
                    price_with_discount=product_variant.best_price,
                    tax_tps= (product_variant.best_price * tps/100).quantize(Decimal("0.01")),
                    tax_tvq= (product_variant.best_price * tvq/100).quantize(Decimal("0.01"))
                )

        if order is None:
            order = Order.objects.create(total_amount=0, status=Order.Status.CART, client=request.user)
            orderline = OrderLine.objects.create(
                order=order, 
                product_variant=product_variant, 
                quantity=1, 
                price=product_variant.price, 
                price_with_discount=product_variant.best_price,
                tax_tps= (product_variant.best_price * tps/100).quantize(Decimal("0.01")),
                tax_tvq= (product_variant.best_price * tvq/100).quantize(Decimal("0.01"))
            )

        orderlines = OrderLine.objects.filter(order=order)
        return render(request, self.template_name, {"order": order, "orderlines": orderlines})


class CartView(View):
    template_name="shopKingApp/panier.html"

    def get(self, request):
        return render(request, self.template_name)