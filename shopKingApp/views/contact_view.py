from django.conf import settings
from django.contrib import messages
from django.core.mail import EmailMessage
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.views import View
import logging

from shopKingApp.forms import ContactForm

logger = logging.getLogger(__name__)


class ContactView(View):
    template_name = "shopKingApp/contact.html"

    def get(self, request):
        return render(request, self.template_name, {"form": ContactForm()})

    def post(self, request):
        form = ContactForm(request.POST)
        if not form.is_valid():
            return render(request, self.template_name, {"form": form})

        data = form.cleaned_data
        html_content = render_to_string("emails/contact.html", {
            "user_name": data["name"],
            "user_email": data["email"],
            "subject": data["subject"],
            "message": data["message"],
        })

        email = EmailMessage(
            subject=f"[Contact] {data['subject']}",
            body=html_content,
            from_email=settings.FROM_MAIL_CONTACT,
            to=[settings.TO_MAIL_CONTACT],
            reply_to=[data["email"]],
            cc=[data["email"]],
        )
        email.content_subtype = "html"

        try:
            email.send()
            logger.info("Courriel de contact envoyé")
        except Exception:
            logger.exception("Échec de l'envoi du courriel de contact")
            messages.error(request, "L'envoi a échoué, réessayez plus tard.")
            return render(request, self.template_name, {"form": form})

        messages.success(request, "Votre message a bien été envoyé.")
        return redirect("contact")