from django.views.generic.base import View
from django.shortcuts import get_object_or_404, redirect, render
from django.conf import settings
from django.contrib.auth import authenticate, login,logout
from django.contrib import messages
from ..forms import RegisterForm, LoginForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.template.loader import render_to_string
from django.core.mail import EmailMessage
import logging
import os

logger = logging.getLogger(__name__)

class LoginView(View):
    template_name = "shopKingApp/login.html"

    def get(self, request):
        return render(request, self.template_name, {"form": LoginForm(request)})

    def post(self, request):
        form = LoginForm(request, data=request.POST)
        user = authenticate(request,username=request.POST.get("username"),password=request.POST.get("password"),)
        if user:
            login(request, user)
            return redirect("index")

        messages.error(request, "Nom d'utilisateur ou mot de passe invalide.")
        return render(request, self.template_name, {"form": form})
    
class RegisterView(View):
    template_name = "shopKingApp/register.html"
    def get(self, request):
        form = RegisterForm()
        return render(request, self.template_name, {"form": form})

    def post(self, request):
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            user = authenticate(request,username=form.cleaned_data["username"],password=form.cleaned_data["password1"])

            html_content = render_to_string("emails/register.html", {"user_name": user.username,"site_url": request.build_absolute_uri("/")})
            email = EmailMessage(
                 subject=f"Bienvenue {user.username} ",
                 body=html_content,
                 from_email=os.environ["FROM_MAIL_CONTACT"],
                 to=[user.email]
                 )
            email.content_subtype = "html"
            try:
                email.send()
                logger.info("Courriel de bienvenue envoyé (user_id=%s)", user.pk)
            except Exception:
                logger.exception("Échec de l'envoi du courriel de bienvenue (user_id=%s)", user.pk)
                messages.error(request, "L'envoi a échoué, réessayez plus tard.")

            if user is not None:
                login(request, user)
                messages.add_message(request, messages.SUCCESS, "Compte créé avec succès !")
            return redirect('index')

        return render(request, self.template_name, {"form": form})
    
class AccountView(View):
    template_name = "shopKingApp/account.html"
    def get(self, request):
        form = RegisterForm()
        return render(request, self.template_name, {"form": form})
    

class LogoutView(View):
    def post(self, request):
        if not request.user.is_authenticated:
            return redirect(f"{settings.LOGIN_URL}?next={request.path}")

        logout(request)
        return redirect("index")