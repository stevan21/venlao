from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError

from .images import optimize_image
from .models import Creation


class CreationForm(forms.ModelForm):
    class Meta:
        model = Creation
        fields = ("image", "title", "description", "price_from", "delay", "is_published")
        widgets = {
            "image": forms.FileInput(attrs={"accept": "image/*"}),
            "title": forms.TextInput(attrs={"placeholder": "Ex. Robe bustier en pagne"}),
            "description": forms.Textarea(attrs={"rows": 4, "placeholder": "Matières, technique, tailles disponibles…"}),
            "price_from": forms.NumberInput(attrs={"min": 0, "step": 500, "placeholder": "25000"}),
            "delay": forms.TextInput(attrs={"placeholder": "Ex. 7 jours"}),
        }

    def __init__(self, *args, pro=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._dims = None
        if pro and not self.instance.pk and pro.default_delay:
            self.fields["delay"].initial = pro.default_delay
        if self.instance.pk:
            self.fields["image"].required = False
            self.fields["image"].help_text = "Laissez vide pour garder la photo actuelle."

    def clean_image(self):
        image = self.cleaned_data.get("image")
        if not image or "image" not in self.changed_data:
            return image
        max_mb = settings.NYANGA_MAX_UPLOAD_MB
        if image.size > max_mb * 1024 * 1024:
            raise ValidationError(f"Photo trop lourde (maximum {max_mb} Mo).")
        content, w, h = optimize_image(image)
        self._dims = (w, h)
        return content

    def save(self, commit=True):
        obj = super().save(commit=False)
        if self._dims:
            obj.image_width, obj.image_height = self._dims
        if commit:
            obj.save()
        return obj
