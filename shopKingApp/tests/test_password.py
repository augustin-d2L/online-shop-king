from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.test import TestCase


class PasswordValidationTests(TestCase):
    def test_weak_passwords_rejected(self):
        for pwd in ["123456", "password", "abc", "12345678"]:
            with self.subTest(pwd=pwd):
                with self.assertRaises(ValidationError):
                    validate_password(pwd)

    def test_strong_password_accepted(self):
        validate_password("Xk9#mPq2vL!")