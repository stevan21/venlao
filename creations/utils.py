from accounts.models import City

ALL_CITIES = "toutes"


def resolve_city(request):
    """Ville choisie dans ?ville=… ; par défaut la ville marquée « par défaut » (Yaoundé).

    Renvoie None quand la cliente a choisi « Toutes les villes ».
    """
    if not hasattr(request, "_nyanga_city"):
        slug = request.GET.get("ville")
        city = None
        if slug != ALL_CITIES:
            if slug:
                city = City.objects.filter(slug=slug).first()
            if city is None:
                city = City.objects.filter(is_default=True).first()
        request._nyanga_city = city
    return request._nyanga_city
