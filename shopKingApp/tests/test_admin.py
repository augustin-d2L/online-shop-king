from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from shopKingApp.models import Product, ProductVariant


class ProductDeleteAdminTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser('admin', 'admin@test.com', 'pwd'))
        self.product = Product.objects.create(name='Couronne')
        self.variant = ProductVariant.objects.create(product=self.product, sku='C-1', price=10, stock_quantity=1)

    def test_supprimer_produit_avec_une_seule_variante(self):
        url = reverse('admin:shopKingApp_product_delete', args=[self.product.pk])
        self.client.post(url, {'post': 'yes'})
        self.assertFalse(Product.objects.exists())
        self.assertFalse(ProductVariant.objects.exists())

    def test_derniere_variante_toujours_protegee_dans_panneau_variantes(self):
        url = reverse('admin:shopKingApp_productvariant_delete', args=[self.variant.pk])
        self.client.post(url, {'post': 'yes'})
        self.assertTrue(ProductVariant.objects.exists())
