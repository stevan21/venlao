from django.contrib.auth.models import AbstractUser
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from .utils import format_phone, whatsapp_url


class Profession(models.TextChoices):
    """Les seuls métiers autorisés à ouvrir un espace pro."""

    COUTURE = "couture", "Couturière"
    ONGLES = "ongles", "Prothésiste ongulaire"
    CILS = "cils", "Experte en extensions de cils"
    SOURCILS = "sourcils", "Spécialiste microblading & shading"
    COSMETIQUE = "cosmetique", "Fabricante de produits cosmétiques"


# Libellés courts pour les filtres du fil.
CATEGORY_LABELS = {
    Profession.COUTURE: "Couture",
    Profession.ONGLES: "Ongles",
    Profession.CILS: "Cils",
    Profession.SOURCILS: "Microblading & shading",
    Profession.COSMETIQUE: "Cosmétiques",
}

PROFESSION_HINTS = {
    Profession.COUTURE: "Robes, kaba, tenues de cérémonie",
    Profession.ONGLES: "Gel, capsules, semi-permanent, nail art",
    Profession.CILS: "Cil à cil, volume russe, rehaussement",
    Profession.SOURCILS: "Sourcils poil à poil, poudrés, combo",
    Profession.COSMETIQUE: "Beurres, huiles, soins peau et cheveux",
}

CATEGORY_COLORS = {
    Profession.COUTURE: "#4c1d95",
    Profession.ONGLES: "#7c3aed",
    Profession.CILS: "#2e1065",
    Profession.SOURCILS: "#6d28d9",
    Profession.COSMETIQUE: "#5b21b6",
}


class User(AbstractUser):
    """Compte cliente ou pro. Le champ username contient le numéro de téléphone normalisé."""

    @property
    def is_pro(self):
        return hasattr(self, "pro_profile")

    @property
    def phone_display(self):
        return format_phone(self.username) if self.username.isdigit() else self.username


class City(models.Model):
    name = models.CharField("nom", max_length=60)
    country = models.CharField("pays", max_length=60)
    slug = models.SlugField(unique=True)
    is_default = models.BooleanField(
        "ville par défaut", default=False, help_text="Ville affichée en premier dans le fil."
    )
    order = models.PositiveSmallIntegerField("ordre", default=10)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "ville"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
        if self.is_default:
            City.objects.exclude(pk=self.pk).filter(is_default=True).update(is_default=False)


class ProProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="pro_profile")
    business_name = models.CharField("nom de l’atelier ou de la marque", max_length=60)
    slug = models.SlugField(unique=True, max_length=80, editable=False)
    profession = models.CharField("métier", max_length=20, choices=Profession.choices)
    city = models.ForeignKey(City, on_delete=models.PROTECT, related_name="pros", verbose_name="ville")
    district = models.CharField("quartier", max_length=60)
    whatsapp = models.CharField("numéro WhatsApp", max_length=16)
    experience_years = models.PositiveSmallIntegerField("années d’expérience", null=True, blank=True)
    references = models.TextField("références et spécialités", max_length=500, blank=True)
    default_delay = models.CharField("délai habituel", max_length=60, blank=True)
    avatar = models.ImageField("logo ou photo", upload_to="avatars/", blank=True)
    is_verified = models.BooleanField("vérifiée", default=False)
    is_active = models.BooleanField(
        "active", default=True, help_text="Décocher pour masquer le profil et ses créations."
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "profil pro"
        verbose_name_plural = "profils pro"
        ordering = ["business_name"]

    def __str__(self):
        return self.business_name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.business_name)[:70] or "pro"
            slug, i = base, 2
            while ProProfile.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug, i = f"{base}-{i}", i + 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("pro_detail", args=[self.slug])

    @property
    def category_label(self):
        return CATEGORY_LABELS[self.profession]

    @property
    def color(self):
        return CATEGORY_COLORS[self.profession]

    @property
    def initials(self):
        words = [w for w in self.business_name.split() if w[:1].isupper()]
        return "".join(w[0] for w in words[:2]) or self.business_name[:1].upper()

    @property
    def whatsapp_display(self):
        return format_phone(self.whatsapp)

    def whatsapp_link(self, text=""):
        return whatsapp_url(self.whatsapp, text)
