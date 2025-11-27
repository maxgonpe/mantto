from django import template

register = template.Library()


@register.filter
def es_admin(user):
    """Verifica si el usuario es administrador"""
    if not user or not user.is_authenticated:
        return False
    try:
        return user.perfilusuario.es_administrador
    except:
        # Si no tiene perfil, crear uno
        from mantto.models import PerfilUsuario
        perfil, created = PerfilUsuario.objects.get_or_create(user=user)
        return perfil.es_administrador


@register.filter
def get_item(dictionary, key):
    """Obtiene un item de un diccionario usando una clave"""
    if dictionary is None:
        return None
    return dictionary.get(key)

