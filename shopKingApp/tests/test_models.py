from datetime import timedelta
from decimal import Decimal

import django
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase
from django.utils import timezone

from shopKingApp.models import (
    Attribute,
    AttributeValue,
    Category,
    Client,
    Config,
    Discount,
    Order,
    OrderLine,
    Product,
    ProductImage,
    ProductVariant,
)


# ---------------------------------------------------------------------------
# Fabriques : créent des objets valides, on ne change que ce qu'on teste
# ---------------------------------------------------------------------------

def make_client(**kwargs):
    data = {
        'name': 'Alice Tremblay',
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


class ConstraintAssertions:
    """Vérifie qu'une contrainte est appliquée par la base ET par full_clean()."""

    def assertDbRejects(self, create):
        # transaction.atomic() est nécessaire : après une IntegrityError,
        # la transaction du test est cassée et plus aucune requête ne passe.
        with self.assertRaises(IntegrityError), transaction.atomic():
            create()

    def assertCleanRejects(self, instance, message, exclude=None):
        with self.assertRaises(ValidationError) as ctx:
            instance.full_clean(exclude=exclude)
        self.assertIn(message, ctx.exception.messages)

    def assertUniqueCleanRejects(self, instance, message):
        # Avant Django 5.1, une UniqueConstraint sans `condition` ignore
        # violation_error_message et affiche le message par défaut de Django.
        if django.VERSION >= (5, 1):
            self.assertCleanRejects(instance, message)
        else:
            with self.assertRaises(ValidationError):
                instance.full_clean()


# ---------------------------------------------------------------------------
# Product / ProductImage
# ---------------------------------------------------------------------------

class ProductTests(TestCase):

    def test_str(self):
        self.assertEqual(str(make_product(name='Chandail')), 'Chandail')

    def test_created_at_rempli_automatiquement(self):
        self.assertIsNotNone(make_product().created_at)

    def test_ordering_par_nom(self):
        make_product(name='Zèbre')
        make_product(name='Abeille')
        self.assertEqual(
            list(Product.objects.values_list('name', flat=True)),
            ['Abeille', 'Zèbre'],
        )

    def test_suppression_image_affichee_met_null(self):
        image = ProductImage.objects.create(image='product_images/a.jpg')
        product = make_product(display_image=image)
        image.delete()
        product.refresh_from_db()
        self.assertIsNone(product.display_image)

    def test_acces_aux_variantes(self):
        product = make_product()
        make_variant(product=product, sku='A')
        make_variant(product=product, sku='B')
        self.assertEqual(product.variants.count(), 2)

    def test_suppression_produit_supprime_ses_variantes(self):
        product = make_product()
        make_variant(product=product)
        product.delete()
        self.assertFalse(ProductVariant.objects.exists())

    def test_acces_aux_categories(self):
        product = make_product()
        category = Category.objects.create(name='Vêtements')
        category.products.add(product)
        self.assertIn(category, product.categories.all())


class ProductImageTests(TestCase):

    def test_ordering_par_order(self):
        ProductImage.objects.create(image='b.jpg', order=2)
        ProductImage.objects.create(image='a.jpg', order=1)
        self.assertEqual(
            list(ProductImage.objects.values_list('order', flat=True)),
            [1, 2],
        )

    def test_order_par_defaut_zero(self):
        self.assertEqual(ProductImage.objects.create(image='a.jpg').order, 0)

    def test_str(self):
        image = ProductImage.objects.create(image='product_images/a.jpg')
        self.assertEqual(str(image), f'Image {image.pk} (product_images/a.jpg)')

    def test_image_partagee_entre_variantes(self):
        image = ProductImage.objects.create(image='a.jpg')
        v1 = make_variant(sku='A')
        v2 = make_variant(sku='B')
        v1.images.add(image)
        v2.images.add(image)
        self.assertEqual(image.variants.count(), 2)


# ---------------------------------------------------------------------------
# ProductVariant
# ---------------------------------------------------------------------------

class ProductVariantTests(ConstraintAssertions, TestCase):

    def test_str(self):
        variant = make_variant(product=make_product(name='T-shirt'), sku='TS-RED')
        self.assertEqual(str(variant), 'T-shirt - TS-RED')

    def test_sku_unique(self):
        make_variant(sku='DOUBLON')
        self.assertDbRejects(lambda: make_variant(sku='DOUBLON'))

    def test_prix_negatif_refuse(self):
        self.assertDbRejects(lambda: make_variant(price=Decimal('-1.00')))

    def test_prix_negatif_message(self):
        variant = ProductVariant(
            product=make_product(), price=Decimal('-1.00'), sku='X', stock_quantity=1
        )
        self.assertCleanRejects(variant, 'Le prix ne peut pas être négatif.')

    def test_prix_zero_accepte(self):
        make_variant(price=Decimal('0.00'))

    def test_attributs(self):
        couleur = Attribute.objects.create(name='Couleur')
        rouge = AttributeValue.objects.create(attribute=couleur, value='Rouge')
        variant = make_variant()
        variant.attributes.add(rouge)
        self.assertIn(variant, rouge.variant_attributes.all())


# ---------------------------------------------------------------------------
# Attribute / AttributeValue
# ---------------------------------------------------------------------------

class AttributeTests(ConstraintAssertions, TestCase):

    def setUp(self):
        self.couleur = Attribute.objects.create(name='Couleur')

    def test_nom_unique(self):
        self.assertDbRejects(lambda: Attribute.objects.create(name='Couleur'))

    def test_str_attribut(self):
        self.assertEqual(str(self.couleur), 'Couleur')

    def test_str_valeur(self):
        rouge = AttributeValue.objects.create(attribute=self.couleur, value='Rouge')
        self.assertEqual(str(rouge), 'Couleur : Rouge')

    def test_valeur_unique_par_attribut(self):
        AttributeValue.objects.create(attribute=self.couleur, value='Rouge')
        self.assertDbRejects(
            lambda: AttributeValue.objects.create(attribute=self.couleur, value='Rouge')
        )

    def test_valeur_unique_message(self):
        AttributeValue.objects.create(attribute=self.couleur, value='Rouge')
        doublon = AttributeValue(attribute=self.couleur, value='Rouge')
        self.assertUniqueCleanRejects(doublon, 'Cette valeur existe déjà pour cet attribut.')

    def test_meme_valeur_sur_deux_attributs(self):
        motif = Attribute.objects.create(name='Motif')
        AttributeValue.objects.create(attribute=self.couleur, value='Uni')
        AttributeValue.objects.create(attribute=motif, value='Uni')
        self.assertEqual(AttributeValue.objects.filter(value='Uni').count(), 2)

    def test_acces_aux_valeurs(self):
        AttributeValue.objects.create(attribute=self.couleur, value='Rouge')
        AttributeValue.objects.create(attribute=self.couleur, value='Bleu')
        self.assertEqual(self.couleur.values.count(), 2)

    def test_suppression_attribut_supprime_ses_valeurs(self):
        AttributeValue.objects.create(attribute=self.couleur, value='Rouge')
        self.couleur.delete()
        self.assertFalse(AttributeValue.objects.exists())


# ---------------------------------------------------------------------------
# Category
# ---------------------------------------------------------------------------

class CategoryTests(TestCase):

    def test_str(self):
        self.assertEqual(str(Category.objects.create(name='Chaussures')), 'Chaussures')

    def test_image_optionnelle(self):
        Category(name='Sans image').full_clean()

    def test_produit_dans_plusieurs_categories(self):
        product = make_product()
        a = Category.objects.create(name='Homme')
        b = Category.objects.create(name='Été')
        a.products.add(product)
        b.products.add(product)
        self.assertEqual(product.categories.count(), 2)


# ---------------------------------------------------------------------------
# Discount
# ---------------------------------------------------------------------------

class DiscountTests(ConstraintAssertions, TestCase):

    def test_str(self):
        self.assertEqual(str(make_discount(name='Black Friday')), 'Black Friday')

    def test_type_par_defaut_montant_fixe(self):
        self.assertEqual(make_discount().type_discount, Discount.Type.AMOUNT)

    def test_fin_avant_debut_refusee(self):
        now = timezone.now()
        self.assertDbRejects(
            lambda: make_discount(start_date=now, end_date=now - timedelta(days=1))
        )

    def test_fin_egale_debut_refusee(self):
        now = timezone.now()
        self.assertDbRejects(lambda: make_discount(start_date=now, end_date=now))

    def test_dates_message(self):
        now = timezone.now()
        discount = Discount(name='X', start_date=now, end_date=now, amount=Decimal('5'))
        self.assertCleanRejects(
            discount, 'La date de fin doit être après la date de début.'
        )

    def test_montant_zero_refuse(self):
        self.assertDbRejects(lambda: make_discount(amount=Decimal('0.00')))

    def test_montant_negatif_refuse(self):
        self.assertDbRejects(lambda: make_discount(amount=Decimal('-5.00')))

    def test_pourcentage_superieur_a_100_refuse(self):
        self.assertDbRejects(
            lambda: make_discount(type_discount=Discount.Type.PERCENTAGE, amount=Decimal('100.01'))
        )

    def test_pourcentage_message(self):
        now = timezone.now()
        discount = Discount(
            name='X',
            start_date=now,
            end_date=now + timedelta(days=1),
            amount=Decimal('150'),
            type_discount=Discount.Type.PERCENTAGE,
        )
        self.assertCleanRejects(discount, 'Un pourcentage ne peut pas dépasser 100.')

    def test_pourcentage_100_accepte(self):
        make_discount(type_discount=Discount.Type.PERCENTAGE, amount=Decimal('100.00'))

    def test_montant_fixe_superieur_a_100_accepte(self):
        make_discount(type_discount=Discount.Type.AMOUNT, amount=Decimal('150.00'))

    def test_remise_sur_variantes_et_categories(self):
        discount = make_discount()
        variant = make_variant()
        category = Category.objects.create(name='Soldes')
        discount.discounted_products.add(variant)
        discount.discounted_categories.add(category)
        self.assertIn(discount, variant.discounts.all())
        self.assertIn(discount, category.discounts.all())


# ---------------------------------------------------------------------------
# Order
# ---------------------------------------------------------------------------

class OrderTests(ConstraintAssertions, TestCase):

    def setUp(self):
        self.client_obj = make_client()

    def test_statut_par_defaut_panier(self):
        self.assertEqual(make_order(client=self.client_obj).status, Order.Status.CART)

    def test_str(self):
        order = make_order(client=self.client_obj)
        self.assertEqual(str(order), f'Order {order.pk} - Alice Tremblay - panier')

    def test_panier_sans_date_accepte(self):
        self.assertIsNone(make_order(client=self.client_obj).order_date)

    def test_commande_payee_sans_date_refusee(self):
        self.assertDbRejects(
            lambda: make_order(client=self.client_obj, status=Order.Status.PAID)
        )

    def test_date_requise_message(self):
        order = Order(client=self.client_obj, total_amount=0, status=Order.Status.SENT)
        self.assertCleanRejects(order, 'Une commande hors panier doit avoir une date.')

    def test_commande_payee_avec_date_acceptee(self):
        make_order(
            client=self.client_obj, status=Order.Status.PAID, order_date=timezone.now()
        )

    def test_total_negatif_refuse(self):
        self.assertDbRejects(
            lambda: make_order(client=self.client_obj, total_amount=Decimal('-1.00'))
        )

    def test_un_seul_panier_par_client(self):
        make_order(client=self.client_obj)
        self.assertDbRejects(lambda: make_order(client=self.client_obj))

    def test_un_seul_panier_message(self):
        make_order(client=self.client_obj)
        second = Order(client=self.client_obj, total_amount=0)
        self.assertCleanRejects(second, 'Ce client a déjà un panier en cours.')

    def test_deux_clients_ont_chacun_un_panier(self):
        make_order(client=self.client_obj)
        make_order(client=make_client(email='bob@example.com'))
        self.assertEqual(Order.objects.filter(status=Order.Status.CART).count(), 2)

    def test_plusieurs_commandes_payees_et_un_panier(self):
        now = timezone.now()
        for _ in range(3):
            make_order(client=self.client_obj, status=Order.Status.PAID, order_date=now)
        make_order(client=self.client_obj)
        self.assertEqual(self.client_obj.orders.count(), 4)

    def test_nouveau_panier_apres_paiement(self):
        cart = make_order(client=self.client_obj)
        cart.status = Order.Status.PAID
        cart.order_date = timezone.now()
        cart.save()
        make_order(client=self.client_obj)

    def test_client_avec_commandes_non_supprimable(self):
        make_order(client=self.client_obj)
        with self.assertRaises(ProtectedError):
            self.client_obj.delete()

    def test_ordering_recentes_d_abord_paniers_a_la_fin(self):
        now = timezone.now()
        ancienne = make_order(
            client=self.client_obj, status=Order.Status.PAID, order_date=now - timedelta(days=5)
        )
        recente = make_order(client=self.client_obj, status=Order.Status.PAID, order_date=now)
        panier = make_order(client=self.client_obj)
        self.assertEqual(list(Order.objects.all()), [recente, ancienne, panier])


# ---------------------------------------------------------------------------
# OrderLine
# ---------------------------------------------------------------------------

class OrderLineTests(ConstraintAssertions, TestCase):

    def setUp(self):
        self.order = make_order()
        self.variant = make_variant(sku='TS-RED')

    def make_line(self, **kwargs):
        data = {
            'order': self.order,
            'product_variant': self.variant,
            'quantity': 1,
            'price': Decimal('20.00'),
        }
        data.update(kwargs)
        return OrderLine.objects.create(**data)

    def build_line(self, **kwargs):
        data = {
            'order': self.order,
            'product_variant': self.variant,
            'quantity': 1,
            'price': Decimal('20.00'),
        }
        data.update(kwargs)
        return OrderLine(**data)

    def test_str(self):
        line = self.make_line()
        self.assertEqual(
            str(line),
            f'OrderLine {line.pk} - Order {self.order.pk} - Product Variant TS-RED',
        )

    def test_ligne_valide(self):
        self.build_line(
            price_with_discount=Decimal('15.00'),
            tax_tps=Decimal('0.75'),
            tax_tvq=Decimal('1.50'),
        ).full_clean()

    def test_meme_variante_deux_fois_refusee(self):
        self.make_line()
        self.assertDbRejects(lambda: self.make_line(quantity=2))

    def test_meme_variante_message(self):
        self.make_line()
        self.assertUniqueCleanRejects(
            self.build_line(), 'Cette variante est déjà dans la commande.'
        )

    def test_meme_variante_dans_deux_commandes(self):
        self.make_line()
        self.make_line(order=make_order(client=make_client(email='bob@example.com')))
        self.assertEqual(self.variant.order_lines.count(), 2)

    def test_quantite_zero_refusee(self):
        self.assertDbRejects(lambda: self.make_line(quantity=0))

    def test_quantite_message(self):
        self.assertCleanRejects(
            self.build_line(quantity=0), "La quantité doit être d'au moins 1."
        )

    def test_prix_negatif_refuse(self):
        self.assertDbRejects(lambda: self.make_line(price=Decimal('-1.00')))

    def test_sans_remise_accepte(self):
        self.assertIsNone(self.make_line().price_with_discount)

    def test_prix_remise_egal_au_prix_accepte(self):
        self.make_line(price_with_discount=Decimal('20.00'))

    def test_prix_remise_superieur_au_prix_refuse(self):
        self.assertDbRejects(lambda: self.make_line(price_with_discount=Decimal('25.00')))

    def test_prix_remise_negatif_refuse(self):
        self.assertDbRejects(lambda: self.make_line(price_with_discount=Decimal('-1.00')))

    def test_prix_remise_message(self):
        self.assertCleanRejects(
            self.build_line(price_with_discount=Decimal('25.00')),
            'Le prix remisé doit être entre 0 et le prix normal.',
        )

    def test_tps_negative_refusee(self):
        self.assertDbRejects(lambda: self.make_line(tax_tps=Decimal('-0.01')))

    def test_tvq_negative_refusee(self):
        self.assertDbRejects(lambda: self.make_line(tax_tvq=Decimal('-0.01')))

    def test_taxes_message(self):
        self.assertCleanRejects(
            self.build_line(tax_tps=Decimal('-1')),
            'Les taxes ne peuvent pas être négatives.',
        )

    def test_variante_vendue_non_supprimable(self):
        self.make_line()
        with self.assertRaises(ProtectedError):
            self.variant.delete()

    def test_suppression_commande_supprime_ses_lignes(self):
        self.make_line()
        self.order.delete()
        self.assertFalse(OrderLine.objects.exists())


# ---------------------------------------------------------------------------
# Client / Config
# ---------------------------------------------------------------------------

class ClientTests(ConstraintAssertions, TestCase):

    def test_str(self):
        self.assertEqual(str(make_client()), 'Alice Tremblay')

    def test_email_unique(self):
        make_client(email='meme@example.com')
        self.assertDbRejects(lambda: make_client(email='meme@example.com'))

    def test_email_invalide(self):
        client = Client(
            name='X', email='pas-un-email', country='CA', city='S',
            street='R', street_number='1', postal_code='G7H',
        )
        with self.assertRaises(ValidationError) as ctx:
            client.full_clean()
        self.assertIn('email', ctx.exception.message_dict)


class ConfigTests(ConstraintAssertions, TestCase):

    def test_str(self):
        self.assertEqual(str(Config.objects.create(key='tps', value='0.05')), 'tps')

    def test_cle_unique(self):
        Config.objects.create(key='tps', value='0.05')
        self.assertDbRejects(lambda: Config.objects.create(key='tps', value='0.06'))