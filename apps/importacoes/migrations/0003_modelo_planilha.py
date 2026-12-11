import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def _trilha():
    """Campos de ModeloPadrao (apps/comum/models/padrao.py)."""
    return [
        ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
        ("criado_em", models.DateTimeField(auto_now_add=True)),
        ("atualizado_em", models.DateTimeField(blank=True, null=True)),
        ("excluido", models.BooleanField(default=False)),
        ("excluido_em", models.DateTimeField(blank=True, null=True)),
        ("atualizado_por", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="%(app_label)s_%(class)s_atualizados", to=settings.AUTH_USER_MODEL)),
        ("criado_por", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="%(app_label)s_%(class)s_criados", to=settings.AUTH_USER_MODEL)),
        ("excluido_por", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="%(app_label)s_%(class)s_excluidos", to=settings.AUTH_USER_MODEL)),
    ]


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("importacoes", "0002_planilha"),
    ]

    operations = [
        migrations.CreateModel(
            name="ModeloPlanilha",
            fields=[
                *_trilha(),
                ("nome", models.CharField(max_length=60)),
                ("mapeamento", models.JSONField(default=dict)),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="modelos_planilha", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "modelo de planilha",
                "verbose_name_plural": "modelos de planilha",
                "ordering": ["nome"],
            },
        ),
    ]
