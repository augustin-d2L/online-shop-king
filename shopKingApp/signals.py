from django.db.models import ProtectedError
from django.db.models.signals import pre_save, post_delete, pre_delete
from django.dispatch import receiver
from .models import Category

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