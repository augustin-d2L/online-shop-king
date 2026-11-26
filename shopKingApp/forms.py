from django import forms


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