import logging
from decimal import Decimal

import requests
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.mail import EmailMessage
from django.db import transaction
from django.http import JsonResponse
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.views import View

from ..models import Order, OrderLine
from .cart_view import cart_totals

logger = logging.getLogger(__name__)

# Site fictif : uniquement le bac à sable, aucun argent réel ne peut circuler
PAYPAL_API = "https://api-m.sandbox.paypal.com"


class PaymentError(Exception):
    """Son message est affiché au client."""


def call_paypal(method, path, **kwargs):
    token = requests.post(
        f"{PAYPAL_API}/v1/oauth2/token",
        auth=(settings.PAYPAL_CLIENT_ID, settings.PAYPAL_CLIENT_SECRET),
        data={"grant_type": "client_credentials"},
        timeout=10,
    )
    token.raise_for_status()
    response = requests.request(
        method,
        f"{PAYPAL_API}{path}",
        headers={"Authorization": f"Bearer {token.json()['access_token']}"},
        timeout=10,
        **kwargs,
    )
    response.raise_for_status()
    return response.json()


def lock_cart(user):
    """Verrouille le panier, ses lignes et leur stock jusqu'à la fin de la transaction."""
    order = Order.objects.select_for_update().filter(client=user, status=Order.Status.CART).first()
    lines = list(
        OrderLine.objects.select_for_update()
        .filter(order=order)
        .select_related("product_variant__product")
    )
    if not lines:
        raise PaymentError("Votre panier est vide.")
    for line in lines:
        variant = line.product_variant
        if line.quantity > variant.stock_quantity:
            raise PaymentError(f"Il ne reste que {variant.stock_quantity} exemplaire(s) de « {variant.product.name} ».")
    return order, lines

def send_order_confirmation(request, order, lines, capture_id):
    client = order.client
    if not client.email:
        logger.warning("Pas de mail de confirmation : client sans adresse (order_id=%s)", order.pk)
        return

    totals = cart_totals(order)
    items = [{
        "name": line.product_variant.product.name,
        "sku": line.product_variant.sku,
        "attributes": [v.value for v in line.product_variant.get_attribute_values()],
        "quantity": line.quantity,
        "full_price": line.price,
        "price": line.price_with_discount,
    } for line in lines]
    street = " ".join(filter(None, [client.street_number, client.street]))
    city = " ".join(filter(None, [client.city, client.postal_code]))
    context = {
        "order": order,
        "client_name": client.get_full_name() or client.username,
        "capture_id": capture_id,
        "items": items,
        "savings": sum(i["full_price"] - i["price"] for i in items),
        **totals,
        "address_lines": [part for part in (street, city, client.country) if part],
        "site_url": request.build_absolute_uri(reverse("index")),
        "contact_url": request.build_absolute_uri(reverse("contact")),
    }

    def send():
        try:
            email = EmailMessage(
                subject=f"Votre commande Shop King n° {order.pk} est confirmée",
                body=render_to_string("emails/order.html", context),
                from_email=settings.FROM_MAIL_CONTACT,
                to=[client.email],
                reply_to=[settings.TO_MAIL_CONTACT],
            )
            email.content_subtype = "html"
            email.send()
            logger.info("Mail de confirmation de commande envoyé (order_id=%s)", order.pk)
        except Exception:
            logger.exception("Échec de l'envoi du mail de confirmation (order_id=%s)", order.pk)

    transaction.on_commit(send)


class PayPalView(LoginRequiredMixin, View):
    def post(self, request):
        try:
            with transaction.atomic():
                return JsonResponse(self.pay(request))
        except PaymentError as error:
            messages.error(request, str(error))
        except requests.RequestException as error:
            logger.exception(
                "Échec PayPal (user_id=%s, paypal_order_id=%s) : %s",
                request.user.pk,
                request.session.get("paypal_order_id"),
                error.response.text if error.response is not None else "aucune réponse",
            )
            messages.error(request, "Le paiement n'a pas pu être confirmé. Vérifiez votre compte PayPal avant de réessayer.")
        return JsonResponse({}, status=400)


class PayPalCreateView(PayPalView):
    def pay(self, request):
        order, _ = lock_cart(request.user)
        payment = call_paypal("POST", "/v2/checkout/orders", json={
            "intent": "CAPTURE",
            "purchase_units": [{
                # Relie le paiement à notre commande dans le tableau de bord PayPal
                "custom_id": str(order.pk),
                "amount": {"currency_code": "CAD", "value": f"{cart_totals(order)['total']:.2f}"},
            }],
        })
        # Gardé côté serveur : le navigateur ne peut pas nous faire capturer un autre paiement
        request.session["paypal_order_id"] = payment["id"]
        return {"id": payment["id"]}


class PayPalCaptureView(PayPalView):
    def pay(self, request):
        paypal_id = request.session.get("paypal_order_id")
        if not paypal_id:
            raise PaymentError("Aucun paiement en cours.")

        order, lines = lock_cart(request.user)
        total = cart_totals(order)["total"]

        # Vérifié avant la capture : après, l'argent est déjà pris
        payment = call_paypal("GET", f"/v2/checkout/orders/{paypal_id}")
        if Decimal(payment["purchase_units"][0]["amount"]["value"]) != total:
            raise PaymentError("Votre panier a changé pendant le paiement. Rien n'a été débité, recommencez.")

        payment = call_paypal("POST", f"/v2/checkout/orders/{paypal_id}/capture", json={})
        capture = payment["purchase_units"][0]["payments"]["captures"][0]
        if capture["status"] != "COMPLETED":
            logger.error("Capture PayPal non complétée (order_id=%s, capture_id=%s, statut=%s)",
                         order.pk, capture["id"], capture["status"])
            raise PaymentError("PayPal a refusé ou mis en attente le paiement. Vérifiez votre compte PayPal avant de réessayer.")

        for line in lines:
            line.product_variant.stock_quantity -= line.quantity
            line.product_variant.save()
        order.status = Order.Status.PAID
        order.order_date = timezone.now()
        order.total_amount = total
        order.save()

        logger.info("Commande payée (order_id=%s, capture_id=%s)", order.pk, capture["id"])
        send_order_confirmation(request, order, lines, capture["id"])
        messages.success(request, f"Paiement reçu, merci ! Votre commande porte le numéro {order.pk}.")
        return {}
