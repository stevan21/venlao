from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import City, ProProfile, User
from .utils import format_phone, normalize_phone


class PhoneTests(TestCase):
    def test_normalize(self):
        self.assertEqual(normalize_phone("6 55 50 01 01"), "237655500101")
        self.assertEqual(normalize_phone("+237 655-50-01-01"), "237655500101")
        self.assertEqual(normalize_phone("00225 07 55 50 01 08"), "2250755500108")
        with self.assertRaises(ValidationError):
            normalize_phone("12345")

    def test_format(self):
        self.assertEqual(format_phone("237655500101"), "+237 6 55 50 01 01")
        self.assertEqual(format_phone("33612345678"), "+33 6 12 34 56 78")


class SignupTests(TestCase):
    def pro_data(self, **extra):
        data = {
            "u-first_name": "Ornella", "u-phone": "6 55 50 09 09",
            "u-password1": "Cils-Biyem-2026!", "u-password2": "Cils-Biyem-2026!",
            "p-profession": "cils", "p-business_name": "Lash Studio", "p-whatsapp": "",
            "p-city": City.objects.get(slug="yaounde").pk, "p-district": "Biyem-Assi",
        }
        data.update(extra)
        return data

    def test_pro_signup_creates_profile_and_uses_phone_for_whatsapp(self):
        r = self.client.post(reverse("signup_pro"), self.pro_data())
        self.assertRedirects(r, reverse("creation_create"))
        pro = ProProfile.objects.get()
        self.assertEqual(pro.user.username, "237655500909")
        self.assertEqual(pro.whatsapp, "237655500909")
        self.assertEqual(pro.slug, "lash-studio")

    def test_unknown_profession_is_refused(self):
        r = self.client.post(reverse("signup_pro"), self.pro_data(**{"p-profession": "coiffure"}))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.exists())

    def test_login_with_any_phone_format(self):
        User.objects.create_user("237655500909", password="Cils-Biyem-2026!")
        r = self.client.post(reverse("login"), {"username": "655 50 09 09", "password": "Cils-Biyem-2026!"})
        self.assertRedirects(r, reverse("feed"))

    def test_client_signup(self):
        r = self.client.post(reverse("signup_client"), {
            "first_name": "Aïcha", "phone": "699112233",
            "password1": "Mode-Yaounde-26", "password2": "Mode-Yaounde-26",
        })
        self.assertRedirects(r, reverse("feed"))
        self.assertTrue(User.objects.filter(username="237699112233").exists())
