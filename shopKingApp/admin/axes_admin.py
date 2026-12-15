from django.contrib import admin

# On importe axes.admin nous-mêmes pour que ses pages soient enregistrées
# AVANT qu'on les remplace (shopKingApp est chargé avant axes dans INSTALLED_APPS).
import axes.admin
from axes.admin import AccessAttemptAdmin, AccessLogAdmin, AccessFailureLogAdmin
from axes.models import AccessAttempt, AccessLog, AccessFailureLog


# Les pages d'axes utilisent date_hierarchy, qui demande à MySQL de convertir les dates
# avec CONVERT_TZ. Le serveur MySQL du cégep n'a pas les tables de fuseaux horaires,
# donc la liste plante ("Database returned an invalid datetime value").
# On garde les pages d'axes telles quelles, sans la barre de navigation par date.
class AccessAttemptNoDateAdmin(AccessAttemptAdmin):
    date_hierarchy = None


class AccessLogNoDateAdmin(AccessLogAdmin):
    date_hierarchy = None


class AccessFailureLogNoDateAdmin(AccessFailureLogAdmin):
    date_hierarchy = None


for model, model_admin in [
    (AccessAttempt, AccessAttemptNoDateAdmin),
    (AccessLog, AccessLogNoDateAdmin),
    (AccessFailureLog, AccessFailureLogNoDateAdmin),
]:
    if admin.site.is_registered(model):
        admin.site.unregister(model)
        admin.site.register(model, model_admin)
