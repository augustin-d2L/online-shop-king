from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from shopKingApp.models import Category, Product, ProductVariant
User = get_user_model()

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


class ProductListAdminTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser('admin', 'admin@test.com', 'pwd'))

    def test_liste_affiche_stock_total_et_filtre_categorie(self):
        product = Product.objects.create(name='Couronne')
        Category.objects.create(name='Bijoux').products.add(product)
        ProductVariant.objects.create(product=product, sku='C-1', price=10, stock_quantity=3)
        ProductVariant.objects.create(product=product, sku='C-2', price=10, stock_quantity=4)
        response = self.client.get(reverse('admin:shopKingApp_product_changelist'))
        self.assertContains(response, '7 — modifier')
        self.assertContains(response, 'categories__id__exact')

    def test_creation_produit_sans_categorie_refusee(self):
        response = self.client.post(reverse('admin:shopKingApp_product_add'), {
            'name': 'Sceptre', 'description': 'Un sceptre',
            'variants-TOTAL_FORMS': 1, 'variants-INITIAL_FORMS': 0,
            'variants-0-sku': 'S-1', 'variants-0-price': 5, 'variants-0-stock_quantity': 1,
            'Category_products-TOTAL_FORMS': 1, 'Category_products-INITIAL_FORMS': 0, 'Category_products-0-category': '',
        })
        self.assertContains(response, 'Ce champ est obligatoire')
        self.assertFalse(Product.objects.filter(name='Sceptre').exists())

    def test_recherche_dans_la_description(self):
        Product.objects.create(name='Couronne', description='Sertie de rubis')
        Product.objects.create(name='Sceptre', description='En or')
        response = self.client.get(reverse('admin:shopKingApp_product_changelist'), {'q': 'rubis'})
        self.assertEqual([p.name for p in response.context['cl'].result_list], ['Couronne'])


class CategoryAdminTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser('admin', 'admin@test.com', 'pwd'))
        self.category = Category.objects.create(name='Couronnes')
        self.list_url = reverse('admin:shopKingApp_category_changelist')

    def test_liste_avec_categorie_sans_image(self):
        self.assertEqual(self.client.get(self.list_url).status_code, 200)

    def test_suppression_refusee_si_produits_lies(self):
        self.category.products.add(Product.objects.create(name='Couronne'))
        delete_url = reverse('admin:shopKingApp_category_delete', args=[self.category.pk])
        bulk = {'action': 'delete_selected', '_selected_action': [self.category.pk], 'post': 'yes'}
        self.assertContains(self.client.post(delete_url, {'post': 'yes'}), 'Couronne')
        self.assertEqual(self.client.post(self.list_url, bulk).status_code, 200)
        self.assertTrue(Category.objects.exists())
