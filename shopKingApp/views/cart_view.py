from django.views import View
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from ..models import Product, ProductVariant, Order, OrderLine, Config
from decimal import Decimal
from django.db.models import Sum

def get_tax_rates():
    tps = Decimal(Config.objects.get(key="TAX0").value)
    tvq = Decimal(Config.objects.get(key="TAX1").value)
    return tps, tvq

def update_line_amounts(line, tps, tvq):
    variant = line.product_variant
    line.price = variant.price * line.quantity
    line.price_with_discount = variant.best_price * line.quantity
    line.tax_tps = (line.price_with_discount * tps / 100).quantize(Decimal("0.01"))
    line.tax_tvq = (line.price_with_discount * tvq / 100).quantize(Decimal("0.01"))


def get_cart_line(request, line_id):
    return get_object_or_404(
        OrderLine.objects.select_related("product_variant"),
        pk=line_id,
        order__client=request.user,
        order__status=Order.Status.CART,
    )

class AddToCartView(LoginRequiredMixin, View):# TODO verifier une première fois les quantité
    template_name="shopKingApp/panier.html"#attention transaction TODO mettre les save a la fin
    #TODO rendre les quantité dynamique
    #TODO eviter les repetition dans le code
    #TODO total amount dans cart ?
    #TODO ajouter verif comparaison dans le panier VS en stock

    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        product_variant = get_object_or_404(ProductVariant, pk=request.POST.get("variant_id"))
        tps = Decimal(Config.objects.get(key="TAX0").value)
        tvq = Decimal(Config.objects.get(key="TAX1").value)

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

        messages.success(request, f"« {product.name} » a été ajouté au panier.")
        return redirect("product", pk=product.pk)


class CartView(LoginRequiredMixin, View):
    template_name = "shopKingApp/panier.html"

    def get(self, request):
        order = Order.objects.filter(client=request.user, status=Order.Status.CART).first()
        orderlines = (
            OrderLine.objects.filter(order=order)
            .select_related("product_variant__product__display_image")
            .prefetch_related("product_variant__images")
        )

        sums = orderlines.aggregate(
            subtotal=Sum("price_with_discount"),
            tps=Sum("tax_tps"),
            tvq=Sum("tax_tvq"),
        )
        subtotal = sums["subtotal"] or Decimal("0")
        tps = sums["tps"] or Decimal("0")
        tvq = sums["tvq"] or Decimal("0")

        return render(request, self.template_name, {
            "order": order,
            "orderlines": orderlines,
            "subtotal": subtotal,
            "tps": tps,
            "tvq": tvq,
            "total": subtotal + tps + tvq,
        })
    
class UpdateCartLineView(LoginRequiredMixin, View):

    def get(self, request, line_id):
        return redirect("cart")

    def post(self, request, line_id):
        line = get_cart_line(request, line_id)

        try:
            quantity = int(request.POST.get("quantity", ""))
        except ValueError:
            messages.error(request, "Quantité invalide.")
            return redirect("cart")

        if quantity <= 0:
            line.delete()
            messages.success(request, "L'article a été retiré du panier.")
            return redirect("cart")

        stock = line.product_variant.stock_quantity
        if quantity > stock:
            messages.error(request, f"Il ne reste que {stock} exemplaire(s) de cette pièce.")
            return redirect("cart")

        line.quantity = quantity
        update_line_amounts(line, *get_tax_rates())
        line.save()
        messages.success(request, "Quantité mise à jour.")
        return redirect("cart")


class RemoveCartLineView(LoginRequiredMixin, View):

    def get(self, request, line_id):
        return redirect("cart")

    def post(self, request, line_id):
        line = get_cart_line(request, line_id)
        line.delete()
        messages.success(request, "L'article a été retiré du panier.")
        return redirect("cart")
