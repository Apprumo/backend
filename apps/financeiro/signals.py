from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.financeiro.helpers.categorias_padrao import criar_categorias_padrao


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def categorias_da_conta_nova(sender, instance, created, raw=False, **kwargs):
    """Conta nova já começa com as categorias padrão (J6)."""
    if created and not raw:
        criar_categorias_padrao(instance)
