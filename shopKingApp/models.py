from django.db import models
from django.db.models import F, Q
from django.core.exceptions import ValidationError
from decimal import Decimal
from django.utils import timezone
from simple_history.models import HistoricalRecords
from django.contrib.auth.models import AbstractUser

class Product(models.Model):
    name = models.CharField(max_length=100, verbose_name="Nom")
    description = models.TextField(verbose_name="Description")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date d'ajout")
    display_image = models.ForeignKey('ProductImage', on_delete=models.SET_NULL, null=True, blank=True, related_name='displayed_product', verbose_name="Image d'affichage")
    attributes = models.ManyToManyField('Attribute', related_name='products', blank=True, verbose_name="Attributs")
    history = HistoricalRecords(m2m_fields=[attributes])

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Produit'
        verbose_name_plural = 'Produits'
        ordering = ['name']

    @property
    def has_discount(self):
        return any(v.has_discount() for v in self.variants.filter(stock_quantity__gt=0))
    @property
    def original_price(self):
        return min((v.price for v in self.variants.filter(stock_quantity__gt=0)), default=None)
    @property
    def best_price(self):
        return min((v.best_price for v in self.variants.filter(stock_quantity__gt=0)),default=None)

    @property
    def is_available(self):
        return any(v.stock_quantity > 0 for v in self.variants.all())


class ProductImage(models.Model):
    image = models.ImageField(upload_to='product_images/', verbose_name="Image")
    order = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")
    history = HistoricalRecords()

    def __str__(self):
        return f"Image {self.pk} ({self.image.name})"

    class Meta:
        verbose_name = 'Image de produit'
        verbose_name_plural = 'Images de produits'
        ordering = ['order']


class Attribute(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="Nom")
    history = HistoricalRecords()

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Attribut'
        verbose_name_plural = 'Attributs'
        ordering = ['name']


class AttributeValue(models.Model):
    value = models.CharField(max_length=100, verbose_name="Valeur")
    attribute = models.ForeignKey(Attribute, on_delete=models.CASCADE, related_name='values', verbose_name="Attribut")
    history = HistoricalRecords()

    def __str__(self):
        return f"{self.attribute.name} : {self.value}"

    class Meta:
        verbose_name = "Valeur d'attribut"
        verbose_name_plural = "Valeurs d'attributs"
        ordering = ['attribute', 'value']
        constraints = [
            # Pas deux fois « Rouge » pour l'attribut « Couleur »
            models.UniqueConstraint(
                fields=['attribute', 'value'],
                name='attributevalue_unique_per_attribute',
                violation_error_message="Cette valeur existe déjà pour cet attribut.",
            ),
        ]


class ProductVariant(models.Model):
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Prix")
    sku = models.CharField(max_length=100, unique=True, verbose_name="Code SKU")
    stock_quantity = models.PositiveIntegerField(verbose_name="Quantité en stock")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants', verbose_name="Produit")
    images = models.ManyToManyField(ProductImage, related_name='variants', blank=True, verbose_name="Images")
    attribute_values = models.ManyToManyField(AttributeValue, related_name='variants', blank=True, verbose_name="Valeurs d'attributs")
    history = HistoricalRecords(m2m_fields=[images, attribute_values])

    def __str__(self):
        return f"{self.product.name} - {self.sku}"

    class Meta:
        verbose_name = 'Variante de produit'
        verbose_name_plural = 'Variantes de produits'
        ordering = ['product', 'sku']
        constraints = [
            models.CheckConstraint(
                condition=Q(price__gte=0),
                name='variant_price_positive',
                violation_error_message="Le prix ne peut pas être négatif.",
            ),
        ]

    def get_active_discounts(self):
        now = timezone.now()
        actives = Discount.objects.filter(start_date__lte=now, end_date__gte=now)
        return (list(actives.filter(discounted_products=self))+ list(actives.filter(discounted_categories__products=self.product)))
    @property
    def best_price(self):
        prices = [d.apply(self.price) for d in self.get_active_discounts()]
        return min([self.price] + prices)
    
    def has_discount(self):
        return self.best_price < self.price

    def is_last_variant(self):
        return not self.product.variants.exclude(pk=self.pk).exists()

    def delete(self, *args, **kwargs):
        if self.is_last_variant():
            raise ValidationError("Impossible de supprimer la dernière variante d'un produit.")
        return super().delete(*args, **kwargs)

    def get_attribute_values(self):
        return (self.attribute_values
                .filter(attribute__in=self.product.attributes.all())
                .select_related('attribute'))

    def get_attribute_map(self):
        values = {v.attribute_id: v for v in self.get_attribute_values()}
        return {attr: values.get(attr.pk) for attr in self.product.attributes.all()}

    def get_value_for(self, attribute):
        return self.attribute_values.filter(attribute=attribute).first()


class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name="Nom")
    image = models.ImageField(upload_to='category_images/', null=True, blank=True, verbose_name="Image")
    products = models.ManyToManyField(Product, related_name='categories', blank=True, verbose_name="Produits")
    history = HistoricalRecords(m2m_fields=[products])

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Catégorie'
        verbose_name_plural = 'Catégories'
        ordering = ['name']


class Discount(models.Model):
    class Type(models.IntegerChoices):
        AMOUNT = 0, 'montant fixe'
        PERCENTAGE = 1, 'pourcentage'

    name = models.CharField(max_length=100, verbose_name="Nom")
    start_date = models.DateTimeField(verbose_name="Date de début")
    end_date = models.DateTimeField(verbose_name="Date de fin")
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Montant")
    type_discount = models.PositiveSmallIntegerField(choices=Type.choices, default=Type.AMOUNT, verbose_name="Type de remise")
    discounted_products = models.ManyToManyField(ProductVariant, related_name='discounts', blank=True, verbose_name="Variantes concernées")
    discounted_categories = models.ManyToManyField(Category, related_name='discounts', blank=True, verbose_name="Catégories concernées")
    history = HistoricalRecords(m2m_fields=[discounted_products, discounted_categories])
    
    def apply(self, price):
        """Renvoie le prix après application de cette remise (jamais négatif)."""
        if self.type_discount == self.Type.PERCENTAGE:
            result = price * (Decimal("100") - self.amount) / Decimal("100")
        else:
            result = price - self.amount
        return max(result, Decimal("0")).quantize(Decimal("0.01"))

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Remise'
        verbose_name_plural = 'Remises'
        ordering = ['name']
        constraints = [
            models.CheckConstraint(
                condition=Q(end_date__gt=F('start_date')),
                name='discount_end_after_start',
                violation_error_message="La date de fin doit être après la date de début.",
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name='discount_amount_positive',
                violation_error_message="Le montant de la remise doit être positif.",
            ),
            models.CheckConstraint(
                condition=~Q(type_discount=1) | Q(amount__lte=100),
                name='discount_percentage_max_100',
                violation_error_message="Un pourcentage ne peut pas dépasser 100.",
            ),
        ]


class OrderLine(models.Model):
    order = models.ForeignKey('Order', on_delete=models.CASCADE, related_name='order_lines', verbose_name="Commande")
    product_variant = models.ForeignKey(ProductVariant, on_delete=models.PROTECT, related_name='order_lines', verbose_name="Variante")
    quantity = models.PositiveIntegerField(verbose_name="Quantité")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Prix unitaire")
    price_with_discount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Prix remisé")
    tax_tps = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="TPS")
    tax_tvq = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="TVQ")
    history = HistoricalRecords()

    def __str__(self):
        return f"OrderLine {self.id} - Order {self.order_id} - Product Variant {self.product_variant.sku}"

    class Meta:
        verbose_name = 'Ligne de commande'
        verbose_name_plural = 'Lignes de commande'
        ordering = ['order', 'product_variant']
        constraints = [
            # Une variante n'apparaît qu'une fois par commande : on augmente la quantité
            models.UniqueConstraint(
                fields=['order', 'product_variant'],
                name='orderline_unique_variant_per_order',
                violation_error_message="Cette variante est déjà dans la commande.",
            ),
            models.CheckConstraint(
                condition=Q(quantity__gte=1),
                name='orderline_quantity_min_1',
                violation_error_message="La quantité doit être d'au moins 1.",
            ),
            models.CheckConstraint(
                condition=Q(price__gte=0),
                name='orderline_price_positive',
                violation_error_message="Le prix ne peut pas être négatif.",
            ),
            models.CheckConstraint(
                condition=Q(price_with_discount__isnull=True)
                | (Q(price_with_discount__gte=0) & Q(price_with_discount__lte=F('price'))),
                name='orderline_discount_le_price',
                violation_error_message="Le prix remisé doit être entre 0 et le prix normal.",
            ),
            models.CheckConstraint(
                condition=(Q(tax_tps__isnull=True) | Q(tax_tps__gte=0))
                & (Q(tax_tvq__isnull=True) | Q(tax_tvq__gte=0)),
                name='orderline_taxes_positive',
                violation_error_message="Les taxes ne peuvent pas être négatives.",
            ),
        ]


class Order(models.Model):
    class Status(models.IntegerChoices):
        CART = 0, 'panier'
        PAID = 1, 'payé'
        SENT = 2, 'envoyé'
        DELIVERED = 3, 'livré'
        CANCELED = 4, 'annulé'

    order_date = models.DateTimeField(null=True, blank=True, verbose_name="Date de commande")
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Montant total")
    status = models.PositiveSmallIntegerField(choices=Status.choices, default=Status.CART, verbose_name="Statut")
    client = models.ForeignKey('Client', on_delete=models.PROTECT, related_name='orders', verbose_name="Client")
    history = HistoricalRecords()

    def __str__(self):
        return f"Order {self.id} - {self.client} - {self.get_status_display()}"

    # = client si panier, NULL sinon. Rempli automatiquement par save().
    cart_client = models.OneToOneField(
        'Client', null=True, blank=True, editable=False,
        on_delete=models.PROTECT, related_name='+',
    )

    class Meta:
        verbose_name = 'Commande'
        verbose_name_plural = 'Commandes'
        ordering = [F('order_date').desc(nulls_last=True)]
        constraints = [
            # Seul un panier (0) peut ne pas avoir de date
            models.CheckConstraint(
                condition=Q(status=0) | Q(order_date__isnull=False),
                name='order_date_required_unless_cart',
                violation_error_message="Une commande hors panier doit avoir une date.",
            ),
            models.CheckConstraint(
                condition=Q(total_amount__gte=0),
                name='order_total_positive',
                violation_error_message="Le total ne peut pas être négatif.",
            ),
        ]

    def clean(self):
        super().clean()
        if self.status == self.Status.CART and self.client_id:
            if Order.objects.filter(client_id=self.client_id, status=self.Status.CART) \
                            .exclude(pk=self.pk).exists():
                raise ValidationError("Ce client a déjà un panier en cours.")

    def save(self, *args, **kwargs):
        self.cart_client_id = self.client_id if self.status == self.Status.CART else None
        update_fields = kwargs.get('update_fields')
        if update_fields is not None and {'status', 'client'} & set(update_fields):
            kwargs['update_fields'] = set(update_fields) | {'cart_client'}
        super().save(*args, **kwargs)


class Client(AbstractUser):
    country = models.CharField(max_length=100, verbose_name="Pays")
    city = models.CharField(max_length=100, verbose_name="Ville")
    street = models.CharField(max_length=200, verbose_name="Rue")
    street_number = models.CharField(max_length=10, verbose_name="Numéro civique")
    postal_code = models.CharField(max_length=20, verbose_name="Code postal")
    history = HistoricalRecords()

    def __str__(self):
        return self.get_full_name() or self.username

    class Meta:
        verbose_name = 'Client'
        verbose_name_plural = 'Clients'
        ordering = ['username']


class Config(models.Model):
    key = models.CharField(max_length=100, unique=True, verbose_name="Clé")
    value = models.TextField(verbose_name="Valeur")
    history = HistoricalRecords()
    
    def __str__(self):
        return self.key

    class Meta:
        verbose_name = 'Configuration'
        verbose_name_plural = 'Configurations'
        ordering = ['key']