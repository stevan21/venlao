import shutil
import tempfile
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from accounts.models import City, ProProfile, User

from .models import ContactEvent, Creation, Favorite

MEDIA = tempfile.mkdtemp()


def photo(size=(2400, 3200), name="photo.png"):
    buf = BytesIO()
    Image.new("RGBA", size, (200, 20, 90, 255)).save(buf, "PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


@override_settings(MEDIA_ROOT=MEDIA)
class CreationTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def make_pro(self, phone, name, prof, city_slug):
        user = User.objects.create_user(phone, password="Pass-Nyanga-26")
        return ProProfile.objects.create(
            user=user, business_name=name, profession=prof, city=City.objects.get(slug=city_slug),
            district="Bastos", whatsapp=phone,
        )

    def make_creation(self, pro, title):
        c = Creation(pro=pro, title=title, price_from=10000, delay="7 jours")
        c.image.save("x.jpg", photo((60, 80)), save=False)
        c.save()
        return c

    def setUp(self):
        self.yde = self.make_pro("237655500101", "Atelier Yaoundé", "couture", "yaounde")
        self.dla = self.make_pro("237655500107", "Ongles Douala", "ongles", "douala")
        self.c_yde = self.make_creation(self.yde, "Kaba brodé")
        self.c_dla = self.make_creation(self.dla, "French rouge")

    def test_feed_defaults_to_yaounde_then_elsewhere(self):
        r = self.client.get(reverse("feed"))
        self.assertEqual(list(r.context["page"].object_list), [self.c_yde])
        self.assertEqual(r.context["elsewhere"], [self.c_dla])
        self.assertEqual(r.context["elsewhere_cities"], ["Douala"])

    def test_feed_filters(self):
        r = self.client.get(reverse("feed"), {"ville": "toutes", "cat": "ongles"})
        self.assertEqual(list(r.context["page"].object_list), [self.c_dla])
        r = self.client.get(reverse("feed"), {"ville": "toutes", "q": "kaba"})
        self.assertEqual(list(r.context["page"].object_list), [self.c_yde])

    def test_suspended_pro_is_hidden(self):
        self.yde.is_active = False
        self.yde.save()
        self.assertEqual(self.client.get(reverse("creation_detail", args=[self.c_yde.pk])).status_code, 404)

    def test_whatsapp_redirect_is_logged(self):
        r = self.client.get(reverse("contact_creation", args=[self.c_yde.pk]))
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r["Location"].startswith("https://wa.me/237655500101?text="))
        self.assertEqual(ContactEvent.objects.get().creation, self.c_yde)

    def test_toggle_favorite(self):
        client = User.objects.create_user("237699112233", password="Pass-Nyanga-26")
        self.client.force_login(client)
        url = reverse("toggle_favorite", args=[self.c_yde.pk])
        r = self.client.post(url, headers={"X-Requested-With": "fetch"})
        self.assertEqual(r.json(), {"saved": True, "count": 1})
        self.client.post(url, headers={"X-Requested-With": "fetch"})
        self.assertFalse(Favorite.objects.exists())

    def test_publish_resizes_photo(self):
        self.client.force_login(self.yde.user)
        r = self.client.post(reverse("creation_create"), {
            "image": photo(), "title": "Robe sirène", "price_from": 45000, "delay": "10 jours", "is_published": "on",
        })
        self.assertRedirects(r, reverse("dashboard"))
        c = Creation.objects.get(title="Robe sirène")
        self.assertEqual((c.image_width, c.image_height), (1200, 1600))
        self.assertTrue(c.image.name.endswith(".jpg"))
        self.assertEqual(c.category, "couture")

    def test_pro_cannot_edit_others_creation(self):
        self.client.force_login(self.yde.user)
        r = self.client.get(reverse("creation_edit", args=[self.c_dla.pk]))
        self.assertEqual(r.status_code, 404)

    def test_client_is_sent_to_pro_signup(self):
        client = User.objects.create_user("237699112233", password="Pass-Nyanga-26")
        self.client.force_login(client)
        self.assertRedirects(self.client.get(reverse("dashboard")), reverse("signup_pro"))

    def test_pages_render(self):
        self.client.force_login(self.yde.user)
        for url in [reverse("feed"), reverse("creation_detail", args=[self.c_yde.pk]),
                    reverse("pro_detail", args=[self.yde.slug]), reverse("favorites"), reverse("dashboard"),
                    reverse("creation_create"), reverse("creation_edit", args=[self.c_yde.pk]),
                    reverse("profile_edit")]:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.client.logout()
        for url in [reverse("login"), reverse("signup_client"), reverse("signup_pro")]:
            self.assertEqual(self.client.get(url).status_code, 200, url)
