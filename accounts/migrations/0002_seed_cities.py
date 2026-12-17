from django.db import migrations

CITIES = [
    ("Yaoundé", "Cameroun", "yaounde", True, 1),
    ("Douala", "Cameroun", "douala", False, 2),
    ("Abidjan", "Côte d’Ivoire", "abidjan", False, 3),
    ("Dakar", "Sénégal", "dakar", False, 4),
    ("Libreville", "Gabon", "libreville", False, 5),
]


def add_cities(apps, schema_editor):
    City = apps.get_model("accounts", "City")
    for name, country, slug, default, order in CITIES:
        City.objects.get_or_create(slug=slug, defaults={
            "name": name, "country": country, "is_default": default, "order": order,
        })


class Migration(migrations.Migration):
    dependencies = [("accounts", "0001_initial")]
    operations = [migrations.RunPython(add_cities, migrations.RunPython.noop)]
