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
        ("autenticacao", "0004_sessaoencerrada"),
    ]

    operations = [
        migrations.CreateModel(
            name="PreferenciaAparencia",
            fields=[
                *_trilha(),
                ("modo", models.CharField(choices=[("claro", "Claro"), ("escuro", "Escuro"), ("sistema", "Seguir o sistema")], default="sistema", max_length=10)),
                ("paleta", models.CharField(choices=[("azul", "Azul"), ("ardosia", "Ardósia (da marca)"), ("verde", "Verde"), ("roxo", "Roxo"), ("laranja", "Laranja"), ("grafite", "Grafite"), ("personalizada", "Personalizada")], default="azul", max_length=20)),
                ("cor_primaria", models.CharField(blank=True, max_length=7, null=True)),
                ("cores_graficos", models.JSONField(blank=True, default=list)),
                ("usuario", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="preferencia_aparencia", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "preferência de aparência",
                "verbose_name_plural": "preferências de aparência",
            },
        ),
        migrations.CreateModel(
            name="PreferenciaPainel",
            fields=[
                *_trilha(),
                ("quadros", models.JSONField(blank=True, default=list)),
                ("resumo", models.JSONField(blank=True, default=list)),
                ("grafico_carteira", models.JSONField(blank=True, default=dict)),
                ("usuario", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="preferencia_painel", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "preferência do painel",
                "verbose_name_plural": "preferências do painel",
            },
        ),
    ]
