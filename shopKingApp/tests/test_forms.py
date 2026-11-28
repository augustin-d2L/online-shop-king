from django.test import SimpleTestCase

from ..forms import ContactForm  


class ContactFormTests(SimpleTestCase):
    def valid_data(self, **overrides):
        data = {
            "name": "Fantôme",
            "email": "jetable@fantome.com",
            "subject": "Une commande sur mesure",
            "parrain": "011",
            "message": "Je veux la Joconde.",
        }
        data.update(overrides)
        return data

    def test_formulaire_valide(self):
        form = ContactForm(data=self.valid_data())
        self.assertTrue(form.is_valid(), form.errors)

    def test_email_invalide(self):
        form = ContactForm(data=self.valid_data(email="0123456789"))
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_nom_trop_long(self):
        form = ContactForm(data=self.valid_data(name="a" * 101))
        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)