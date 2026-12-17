from django import template

register = template.Library()


@register.filter
def fcfa(value):
    """25000 -> « 25 000 FCFA »"""
    try:
        n = int(value)
    except (TypeError, ValueError):
        return value
    return f"{n:,}".replace(",", " ") + " FCFA"
