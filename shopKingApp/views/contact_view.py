from django.contrib import messages
from django.core.mail import EmailMessage
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.views import View
import os

from shopKingApp.forms import ContactForm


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
            from_email=os.environ["FROM_MAIL_CONTACT"],
            to=[os.environ["TO_MAIL_CONTACT"]],
            reply_to=[data["email"]],
            cc=[data["email"]],
        )
        email.content_subtype = "html"

        try:
            email.send()
            print("email envoyé")
        except Exception:
            messages.error(request, "L'envoi a échoué, réessayez plus tard.")
            return render(request, self.template_name, {"form": form})

        messages.success(request, "Votre message a bien été envoyé.")
        return redirect("contact")