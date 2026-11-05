from django.test import TestCase
from django.urls import reverse

from shopKingApp.models import Category


class ShopViewTests(TestCase):
    def test_affiche_les_categories(self):
        Category.objects.create(name='Couronnes')
        response = self.client.get(reverse('shop'))
        self.assertContains(response, 'Couronnes')

    def test_sans_categorie(self):
        response = self.client.get(reverse('shop'))
        self.assertContains(response, 'Aucune catégorie pour le moment.')
