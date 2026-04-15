from django import template

register = template.Library()

@register.filter
def key(dictionary, key_name):
    """Returns the value of a key in a dictionary."""
    if isinstance(dictionary, dict):
        return dictionary.get(key_name, "")
    return ""
