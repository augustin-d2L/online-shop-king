from django.test import TestCase
from django.urls import reverse

from shopKingApp.models import Category


class ShopPageTests(TestCase):
    def test_accueil_a_un_lien_vers_la_boutique(self):
        response = self.client.get(reverse('index'))
        self.assertContains(response, f'href="{reverse("shop")}"')

    def test_categorie_sans_image_ne_casse_pas_la_page(self):
        Category.objects.create(name='Couronnes')
        response = self.client.get(reverse('shop'))
        self.assertContains(response, 'Couronnes')
        self.assertNotContains(response, '<img')

class IndexPageTests(TestCase):
    def test_accueil_affiche_categories_nouveautes_et_promos(self):
        from datetime import timedelta
        from django.utils import timezone
        from shopKingApp.models import Discount, Product, ProductVariant

        promo = Product.objects.create(name='Sceptre')
        variant = ProductVariant.objects.create(product=promo, sku='S-1', price=100, stock_quantity=1)
        Product.objects.create(name='Tiare')
        Category.objects.create(name='Couronnes').products.add(promo)
        now = timezone.now()
        Discount.objects.create(name='Soldes', start_date=now - timedelta(days=1), end_date=now + timedelta(days=1),
                                amount=10, type_discount=Discount.Type.PERCENTAGE).discounted_products.add(variant)

        response = self.client.get(reverse('index'))
        self.assertEqual(list(response.context['promo_products']), [promo])
        self.assertEqual(response.context['recent_products'][0].name, 'Tiare')
        self.assertContains(response, 'Couronnes')
        self.assertContains(response, '<s class="price-old">', count=2)  # promo + nouveautés

    def test_accueil_affiche_les_categories_les_plus_fournies_depuis_la_bd(self):
        from shopKingApp.models import Product

        couronnes = Category.objects.create(name='Couronnes')
        for number in range(6):
            couronnes.products.add(Product.objects.create(name=f'Couronne {number}'))

        response = self.client.get(reverse('index'))
        recent = response.context['recent_products']
        [section] = response.context['featured_categories']
        self.assertEqual(section['category'], couronnes)
        self.assertEqual(len(section['products']), 2)  # 6 moins les 4 nouveautés
        self.assertFalse(set(section['products']) & set(recent))
        for product in couronnes.products.all():
            self.assertContains(response, f'href="{reverse("product", args=[product.pk])}"')
        self.assertNotContains(response, 'upload.wikimedia.org')

    def test_accueil_sans_produit(self):
        self.assertEqual(self.client.get(reverse('index')).status_code, 200)
