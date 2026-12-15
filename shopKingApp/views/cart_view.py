from django.conf import settings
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


def cart_totals(order):
    sums = OrderLine.objects.filter(order=order).aggregate(
        subtotal=Sum("price_with_discount"),
        tps=Sum("tax_tps"),
        tvq=Sum("tax_tvq"),
    )
    totals = {key: value or Decimal("0") for key, value in sums.items()}
    return {**totals, "total": sum(totals.values())}


def get_cart_line(request, line_id):
    return get_object_or_404(
        OrderLine.objects.select_related("product_variant"),
        pk=line_id,
        order__client=request.user,
        order__status=Order.Status.CART,
    )

class AddToCartView(LoginRequiredMixin, View):

    def get(self, request, pk):
        return redirect("product", pk=pk)

    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk)

        variant_id = request.POST.get("variant_id", "")
        if not variant_id.isdigit():
            messages.error(request, "Choisissez vos options avant d'ajouter au panier.")
            return redirect("product", pk=pk)
        variant = get_object_or_404(ProductVariant, pk=variant_id, product=product)

        try:
            quantity = int(request.POST.get("quantity", "1"))
        except ValueError:
            quantity = 0
        if quantity < 1:
            messages.error(request, "Quantité invalide.")
            return redirect("product", pk=pk)

        order, _ = Order.objects.get_or_create(
            client=request.user,
            status=Order.Status.CART,
            defaults={"total_amount": 0},
        )
        line = OrderLine.objects.filter(order=order, product_variant=variant).first()
        already_in_cart = line.quantity if line else 0

        remaining = variant.stock_quantity - already_in_cart
        if quantity > remaining:
            if remaining <= 0:
                messages.error(request, "Vous avez déjà tout le stock disponible de cette pièce dans votre panier.")
            else:
                messages.error(request, f"Vous ne pouvez en ajouter que {remaining} de plus.")
            return redirect("product", pk=pk)

        if line is None:
            line = OrderLine(order=order, product_variant=variant, quantity=quantity)
        else:
            line.quantity += quantity

        update_line_amounts(line, *get_tax_rates())
        line.save()

        messages.success(request, f"{quantity} × « {product.name} » ajouté au panier.")
        return redirect("product", pk=pk)


class CartView(LoginRequiredMixin, View):
    template_name = "shopKingApp/panier.html"

    def get(self, request):
        order = Order.objects.filter(client=request.user, status=Order.Status.CART).first()
        orderlines = (
            OrderLine.objects.filter(order=order)
            .select_related("product_variant__product__display_image")
            .prefetch_related("product_variant__images")
        )

        return render(request, self.template_name, {
            "order": order,
            "orderlines": orderlines,
            "paypal_client_id": settings.PAYPAL_CLIENT_ID,
            **cart_totals(order),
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