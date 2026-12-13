from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm, PasswordChangeForm
from .models import Client
class ContactForm(forms.Form):
    SUBJECT_CHOICES = [
        ("Voir une pièce en particulier", "Voir une pièce en particulier"),
        ("Proposer une pièce", "Proposer une pièce"),
        ("Une commande sur mesure", "Une commande sur mesure"),
        ("Je suis journaliste (non)", "Je suis journaliste (non)")]

    name = forms.CharField(max_length=100, label="Un pseudonyme")
    email = forms.EmailField(label="Un courriel jetable")
    subject = forms.ChoiceField(choices=SUBJECT_CHOICES, label="C'est au sujet de")
    parrain = forms.CharField(max_length=100, required=False, label="Votre parrain")
    message = forms.CharField(widget=forms.Textarea(attrs={"rows": 4}), max_length=5000, label="La pièce que vous cherchez, même si elle est « au musée »")



class RegisterForm(UserCreationForm):
    email = forms.EmailField(label="Adresse courriel", required=True)

    class Meta(UserCreationForm.Meta):
        model = Client
        fields = ["username", "email", "first_name", "last_name","country", "city", "street", "street_number", "postal_code"]

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if Client.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Cette adresse courriel est déjà utilisée.")
        return email
    
class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Nom d'utilisateur"
        self.fields["password"].label = "Mot de passe"

class AccountForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = ["first_name", "last_name", "country", "city","street", "street_number", "postal_code"]
        labels = {
            "first_name": "Prénom",
            "last_name": "Nom",
            "country": "Pays",
            "city": "Ville",
            "street": "Rue",
            "street_number": "Numéro",
            "postal_code": "Code postal",
        }

class AccountPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['old_password'].widget.attrs.pop('autofocus', None)