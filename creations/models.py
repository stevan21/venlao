import uuid

from django.conf import settings
from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.urls import reverse
from django.utils import timezone

from accounts.models import CATEGORY_LABELS, ProProfile, Profession


def creation_upload_to(instance, filename):
    return f"creations/{timezone.now():%Y/%m}/{uuid.uuid4().hex}.jpg"


class CreationQuerySet(models.QuerySet):
    def visible(self):
        """Créations publiées par des pros actives."""
        return self.filter(is_published=True, pro__is_active=True).select_related("pro", "pro__city")


class Creation(models.Model):
    pro = models.ForeignKey(ProProfile, on_delete=models.CASCADE, related_name="creations", verbose_name="pro")
    title = models.CharField("titre", max_length=80)
    description = models.TextField("description", max_length=1000, blank=True)
    image = models.ImageField("photo", upload_to=creation_upload_to)
    image_width = models.PositiveIntegerField(default=600, editable=False)
    image_height = models.PositiveIntegerField(default=800, editable=False)
    price_from = models.PositiveIntegerField("prix à partir de (FCFA)")
    delay = models.CharField("délai de livraison ou de rendez-vous", max_length=60)
    category = models.CharField(max_length=20, choices=Profession.choices, editable=False, db_index=True)
    is_published = models.BooleanField("visible dans le fil", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = CreationQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "création"

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        self.category = self.pro.profession
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("creation_detail", args=[self.pk])

    @property
    def category_label(self):
        return CATEGORY_LABELS[self.category]

    def whatsapp_message(self):
        return f"Bonjour, j’ai vu votre création « {self.title} » sur Venlao. Est-elle disponible ?"


class Favorite(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorites")
    creation = models.ForeignKey(Creation, on_delete=models.CASCADE, related_name="favorites")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "creation"], name="unique_favorite")]
        ordering = ["-created_at"]
        verbose_name = "favori"


class ContactEvent(models.Model):
    """Une cliente a cliqué sur « Écrire sur WhatsApp ». Sert aux statistiques de la pro."""

    pro = models.ForeignKey(ProProfile, on_delete=models.CASCADE, related_name="contact_events")
    creation = models.ForeignKey(
        Creation, on_delete=models.SET_NULL, null=True, blank=True, related_name="contact_events"
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "contact WhatsApp"
        verbose_name_plural = "contacts WhatsApp"


@receiver(post_delete, sender=Creation)
def delete_creation_image(sender, instance, **kwargs):
    if instance.image:
        instance.image.delete(save=False)
