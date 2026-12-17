from datetime import timedelta
from decimal import Decimal
 
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
 
from shopKingApp.models import (
    Attribute,
    AttributeValue,
    Category,
    Client,
    Discount,
    Order,
    Product,
    ProductVariant,
)

def make_client(**kwargs):
    data = {
        'first_name': 'Alice',
        'last_name': 'Tremblay',
        'email': 'alice@example.com',
        'country': 'Canada',
        'city': 'Saguenay',
        'street': 'Rue Racine',
        'street_number': '123',
        'postal_code': 'G7H 1A1',
    }
    data.update(kwargs)
    return Client.objects.create(**data)
 
 
def make_product(**kwargs):
    data = {'name': 'T-shirt', 'description': 'Un t-shirt en coton'}
    data.update(kwargs)
    return Product.objects.create(**data)
 
 
def make_variant(product=None, **kwargs):
    data = {
        'product': product or make_product(),
        'price': Decimal('20.00'),
        'sku': 'TS-001',
        'stock_quantity': 10,
    }
    data.update(kwargs)
    return ProductVariant.objects.create(**data)
 
 
def make_order(client=None, **kwargs):
    data = {
        'client': client or make_client(),
        'total_amount': Decimal('0.00'),
    }
    data.update(kwargs)
    return Order.objects.create(**data)
 
 
def make_discount(**kwargs):
    now = timezone.now()
    data = {
        'name': 'Soldes',
        'start_date': now,
        'end_date': now + timedelta(days=7),
        'amount': Decimal('10.00'),
    }
    data.update(kwargs)
    return Discount.objects.create(**data)


class ProductTests(TestCase):
    def test_suppression_produit_supprime_ses_variantes(self): 
        product = make_product()
        make_variant(product=product)
        product.delete()
        self.assertFalse(ProductVariant.objects.exists())


class ConstraintAssertions:
    def assertDbRejects(self, create):
        with self.assertRaises(IntegrityError), transaction.atomic():
            create()

class ProductVariantTests(ConstraintAssertions, TestCase):

    def test_sku_unique(self):
        make_variant(sku='DOUBLON')
        self.assertDbRejects(lambda: make_variant(sku='DOUBLON'))

    def test_prix_negatif_refuse(self):
        self.assertDbRejects(lambda: make_variant(price=Decimal('-1.00')))


class AttributeTests(ConstraintAssertions, TestCase):

    def setUp(self):
        self.couleur = Attribute.objects.create(name='Couleur')

    def test_valeur_unique_par_attribut(self):
        AttributeValue.objects.create(attribute=self.couleur, value='Rouge')
        self.assertDbRejects(
            lambda: AttributeValue.objects.create(attribute=self.couleur, value='Rouge')
        )


class CategoryTests(TestCase):

    def test_produit_dans_plusieurs_categories(self):
        product = make_product()
        a = Category.objects.create(name='Homme')
        b = Category.objects.create(name='Été')
        a.products.add(product)
        b.products.add(product)
        self.assertEqual(product.categories.count(), 2)


class DiscountTests(ConstraintAssertions, TestCase):

    def test_fin_avant_debut_refusee(self):
        now = timezone.now()
        self.assertDbRejects(
            lambda: make_discount(start_date=now, end_date=now - timedelta(days=1))
        )

    def test_fin_egale_debut_refusee(self):
        now = timezone.now()
        self.assertDbRejects(lambda: make_discount(start_date=now, end_date=now))
    
    def test_montant_zero_refuse(self):
        self.assertDbRejects(lambda: make_discount(amount=Decimal('0.00')))

    def test_montant_negatif_refuse(self):
        self.assertDbRejects(lambda: make_discount(amount=Decimal('-5.00')))

    def test_pourcentage_superieur_a_100_refuse(self):
        self.assertDbRejects(
            lambda: make_discount(type_discount=Discount.Type.PERCENTAGE, amount=Decimal('100.01'))
        )


class OrderTests(ConstraintAssertions, TestCase):

    def setUp(self):
        self.client_obj = make_client()

    def test_total_negatif_refuse(self):
        self.assertDbRejects(
            lambda: make_order(client=self.client_obj, total_amount=Decimal('-1.00'))
        )


class ClientTests(TestCase):

    def test_email_invalide(self):
        client = Client(
            username='x', first_name='X', email='pas-un-email', country='CA', city='S',
            street='R', street_number='1', postal_code='G7H',
        )
        with self.assertRaises(ValidationError) as ctx:
            client.full_clean()
        self.assertIn('email', ctx.exception.message_dict)