from django.db.models import ProtectedError
from django.db.models.signals import pre_save, post_delete, pre_delete
from django.dispatch import receiver
from .models import Category, Product, ProductImage, ProductVariant

# Signal pour supprimer l'ancienne image d'un post lorsque l'image est modifiée
@receiver(pre_save, sender=Category)
def post_pre_save(sender, instance, **kwargs):
  if instance.pk:
    try:
      old_image = sender.objects.get(pk=instance.pk).image
      if old_image != instance.image:
        old_image.delete(False) # Passez False pour ne pas enregistrer le modèle.
    except Category.DoesNotExist:
      pass

# Empêche la suppression si des produits sont liés
@receiver(pre_delete, sender=Category)
def protect_category_with_products(sender, instance, **kwargs):
    if instance.products.exists():
        raise ProtectedError("Cette catégorie est liée à des produits et ne peut pas être supprimée.", {instance}, )

# Signal pour supprimer l'image associée à un post lorsque le post est supprimé
@receiver(post_delete, sender=Category)
def delete_category_image(sender, instance, **kwargs):
    if instance.image:
        instance.image.delete(save=False)

# Supprime l'ancien fichier quand l'image d'un ProductImage est remplacée
@receiver(pre_save, sender=ProductImage)
def product_image_pre_save(sender, instance, **kwargs):
    if instance.pk:
        old = sender.objects.filter(pk=instance.pk).first()
        if old and old.image != instance.image:
            old.image.delete(False)

# Supprime le fichier sur le disque quand un ProductImage est supprimé
@receiver(post_delete, sender=ProductImage)
def delete_product_image_file(sender, instance, **kwargs):
    if instance.image:
        instance.image.delete(save=False)

# Supprime l'image principale d'un produit supprimé si plus rien ne l'utilise
@receiver(post_delete, sender=Product)
def delete_product_display_image(sender, instance, **kwargs):
    if instance.display_image_id:
        ProductImage.objects.filter(
            pk=instance.display_image_id, variants__isnull=True, displayed_product__isnull=True
        ).delete()


# Signal pour supprimer l'image associée à une variante de produit lorsque la variante est supprimée
@receiver(pre_delete, sender=ProductVariant)
def delete_variant_images(sender, instance, **kwargs):
    if not instance.pk:
      return
    autres_variantes = ProductVariant.objects.exclude(pk=instance.pk)
    orphelines = (ProductImage.objects.filter(variants=instance).exclude(variants__in=autres_variantes))
    for image in orphelines:
        image.delete()


# Supprime l'ancien fichier quand l'image d'un ProductImage est remplacée
@receiver(pre_save, sender=ProductVariant)
def product_image_pre_save(sender, instance, **kwargs):
    if not instance.pk:
        return
    autres_variantes = ProductVariant.objects.exclude(pk=instance.pk)
    orphelines = (ProductImage.objects.filter(variants=instance).exclude(variants__in=autres_variantes))
    for image in orphelines:
        image.delete()