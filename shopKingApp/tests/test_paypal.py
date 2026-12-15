from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.urls import reverse

from shopKingApp.models import Client, Order, OrderLine, Product, ProductVariant


@override_settings(PAYPAL_CLIENT_ID="id", PAYPAL_CLIENT_SECRET="secret")
@patch("shopKingApp.views.paypal_view.call_paypal")
class PayPalTests(TestCase):
    def setUp(self):
        user = Client.objects.create_user("acheteur", password="Xk9#mPq2vL!")
        self.client.force_login(user, backend="django.contrib.auth.backends.ModelBackend")
        product = Product.objects.create(name="Sceptre")
        self.variant = ProductVariant.objects.create(product=product, sku="S-1", price=100, stock_quantity=3)
        self.order = Order.objects.create(client=user, total_amount=0)
        # Comme le panier : les montants sont ceux de la ligne entière
        self.line = OrderLine.objects.create(
            order=self.order, product_variant=self.variant, quantity=2,
            price=200, price_with_discount=200, tax_tps=10, tax_tvq="19.95",
        )

    def create(self, call_paypal):
        call_paypal.return_value = {"id": "PAYPAL-1"}
        return self.client.post(reverse("paypal_create"))

    def capture(self, call_paypal, status="COMPLETED"):
        call_paypal.reset_mock()
        call_paypal.side_effect = [
            {"purchase_units": [{"amount": {"value": "229.95"}}]},
            {"purchase_units": [{"payments": {"captures": [{"id": "C-1", "status": status}]}}]},
        ]
        return self.client.post(reverse("paypal_capture"))

    def assert_not_paid(self):
        self.order.refresh_from_db()
        self.variant.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.CART)
        self.assertEqual(self.variant.stock_quantity, 3)

    def test_paiement_complet(self, call_paypal):
        self.assertEqual(self.create(call_paypal).json(), {"id": "PAYPAL-1"})
        unit = call_paypal.call_args.kwargs["json"]["purchase_units"][0]
        self.assertEqual(unit["amount"], {"currency_code": "CAD", "value": "229.95"})

        self.assertEqual(self.capture(call_paypal).status_code, 200)
        self.order.refresh_from_db()
        self.variant.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.PAID)
        self.assertEqual(str(self.order.total_amount), "229.95")
        self.assertIsNotNone(self.order.order_date)
        self.assertEqual(self.variant.stock_quantity, 1)

    def test_panier_modifie_pendant_le_paiement_nest_pas_debite(self, call_paypal):
        self.create(call_paypal)
        OrderLine.objects.filter(pk=self.line.pk).update(price=300, price_with_discount=300, quantity=3)
        self.assertEqual(self.capture(call_paypal).status_code, 400)
        self.assertEqual(call_paypal.call_count, 1)  # lecture seule, pas de capture
        self.assert_not_paid()

    def test_stock_insuffisant_nest_pas_debite(self, call_paypal):
        self.create(call_paypal)
        ProductVariant.objects.filter(pk=self.variant.pk).update(stock_quantity=1)
        self.assertEqual(self.capture(call_paypal).status_code, 400)
        call_paypal.assert_not_called()

    def test_capture_refusee_laisse_le_panier(self, call_paypal):
        self.create(call_paypal)
        self.assertEqual(self.capture(call_paypal, status="DECLINED").status_code, 400)
        self.assert_not_paid()

    def test_capture_sans_paiement_cree(self, call_paypal):
        self.assertEqual(self.capture(call_paypal).status_code, 400)
        call_paypal.assert_not_called()
        self.assert_not_paid()

    def test_page_panier_affiche_le_bouton(self, call_paypal):
        response = self.client.get(reverse("cart"))
        self.assertContains(response, 'id="paypal-buttons"')
        self.assertEqual(response.context["total"], Decimal("229.95"))
        self.assertEqual(response["Cross-Origin-Opener-Policy"], "same-origin-allow-popups")
