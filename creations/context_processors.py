from accounts.models import City

from .utils import ALL_CITIES, resolve_city


def navigation(request):
    if request.path.startswith("/admin/"):
        return {}
    return {
        "nav_cities": City.objects.all(),
        "current_city": resolve_city(request),
        "all_cities_value": ALL_CITIES,
    }
