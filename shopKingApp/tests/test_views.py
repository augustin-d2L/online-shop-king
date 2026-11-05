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