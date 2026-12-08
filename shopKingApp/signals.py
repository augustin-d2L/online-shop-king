from django.db.models import ProtectedError
from django.db.models.signals import pre_save, post_delete, pre_delete, m2m_changed
from django.dispatch import receiver
import logging

from .models import Category, Product, ProductImage, ProductVariant

logger = logging.getLogger(__name__)

#=== FONCTION UTILITAIRE ===
def delete_orphan_images(image_pks):
    if image_pks:
        deleted, _ = ProductImage.objects.filter(
            pk__in=image_pks,
            variants__isnull=True,
            displayed_product__isnull=True,
        ).delete()
        if deleted:
            logger.info("Images orphelines supprimées (nombre=%s)", deleted)

#=== CATEGORY ===
# Signal pour supprimer l'ancienne image d'un post lorsque l'image est modifiée
@receiver(pre_save, sender=Category)
def post_pre_save(sender, instance, **kwargs):
  if instance.pk:
    try:
      old_image = sender.objects.get(pk=instance.pk).image
      if old_image != instance.image:
        logger.info(
        "Image de catégorie remplacée (category_id=%s)",
        instance.pk
        )
        old_image.delete(False) # Passez False pour ne pas enregistrer le modèle.
    except Category.DoesNotExist:
      pass

# Empêche la suppression si des produits sont liés
@receiver(pre_delete, sender=Category)
def protect_category_with_products(sender, instance, **kwargs):
    if instance.products.exists():
        logger.warning(
        "Suppression de catégorie refusée : des produits y sont associés (category_id=%s)",
        instance.pk
        )
        raise ProtectedError("Cette catégorie est liée à des produits et ne peut pas être supprimée.", {instance}, )

# Signal pour supprimer l'image associée à un post lorsque le post est supprimé
@receiver(post_delete, sender=Category)
def delete_category_image(sender, instance, **kwargs):
    if instance.image:
        instance.image.delete(save=False)


#=== PRODUCT IMAGE ===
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


#=== PRODUCT ===
# Supprime l'image principale d'un produit supprimé si plus rien ne l'utilise
@receiver(post_delete, sender=Product)
def delete_product_display_image(sender, instance, **kwargs):
    if instance.display_image_id:
        delete_orphan_images([instance.display_image_id])


#=== PRODUCT VARIANT ===
@receiver(pre_delete, sender=ProductVariant)
def remember_variant_images(sender, instance, **kwargs):
    instance._image_pks = list(instance.images.values_list("pk", flat=True))


@receiver(post_delete, sender=ProductVariant)
def delete_variant_orphan_images(sender, instance, **kwargs):
    delete_orphan_images(getattr(instance, "_image_pks", []))


@receiver(m2m_changed, sender=ProductVariant.images.through)
def delete_images_removed_from_variant(sender, instance, action, reverse, pk_set, **kwargs):
    if action == "pre_clear":
        instance._cleared_image_pks = (
            [instance.pk] if reverse
            else list(instance.images.values_list("pk", flat=True))
        )
        return

    if action == "post_clear":
        delete_orphan_images(getattr(instance, "_cleared_image_pks", []))
    elif action == "post_remove":
        delete_orphan_images([instance.pk] if reverse else pk_set)