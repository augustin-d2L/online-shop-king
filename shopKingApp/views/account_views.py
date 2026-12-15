from django.views.generic.base import View
from django.shortcuts import get_object_or_404, redirect, render
from django.conf import settings
from django.contrib.auth import authenticate, login,logout,update_session_auth_hash
from django.contrib import messages
from ..forms import RegisterForm, LoginForm, AccountForm, AccountPasswordChangeForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.template.loader import render_to_string
from django.core.mail import EmailMessage
import logging

logger = logging.getLogger(__name__)

class LoginView(View):
    template_name = "shopKingApp/login.html"

    def get(self, request):
        return render(request, self.template_name, {"form": LoginForm(request)})

    def post(self, request):
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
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
            login(request, user,backend="django.contrib.auth.backends.ModelBackend")
            messages.success(request, "Compte créé avec succès !")
            try:
                html_content = render_to_string("emails/register.html", {"user_name": user.username,"site_url": request.build_absolute_uri("/")})
                email = EmailMessage(
                 subject=f"Bienvenue {user.username} ",
                 body=html_content,
                 from_email=settings.FROM_MAIL_CONTACT,
                 to=[user.email]
                 )
                email.content_subtype = "html"
            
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

class LogoutView(View):
    def post(self, request):
        if not request.user.is_authenticated:
            return redirect(f"{settings.LOGIN_URL}?next={request.path}")

        logout(request)
        return redirect("index")

class PasswordChangeView(LoginRequiredMixin, View):
    template_name = "shopKingApp/reset_password.html"

    def get(self, request):
        form = AccountPasswordChangeForm(request.user)
        return render(request, self.template_name, {"form": form})

    def post(self, request):
        form = AccountPasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Mot de passe modifié avec succès.")
            return redirect("account")
        return render(request, self.template_name, {"form": form})


class AccountView(LoginRequiredMixin, View):
    template_name = "shopKingApp/account.html"

    def get(self, request):
        form = AccountForm(instance=request.user)
        return render(request, self.template_name, {"form": form})

    def post(self, request):
        form = AccountForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profil mis à jour.")
            return redirect("account")
        return render(request, self.template_name, {"form": form})
    