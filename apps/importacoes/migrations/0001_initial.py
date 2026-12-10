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

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("cartoes", "0001_initial"),
        ("contas", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Importacao",
            fields=[
                *_trilha(),
                ("tipo", models.CharField(choices=[("conta", "Extrato da conta"), ("fatura", "Fatura do cartão")], max_length=10)),
                ("periodo_inicio", models.DateField()),
                ("periodo_fim", models.DateField()),
                ("formato", models.CharField(max_length=5)),
                ("situacao", models.CharField(choices=[("revisao", "Em revisão"), ("confirmada", "Confirmada")], default="revisao", max_length=12)),
                ("linhas", models.JSONField(default=list)),
                ("quantidade", models.PositiveIntegerField(default=0)),
                ("confirmada_em", models.DateTimeField(blank=True, null=True)),
                ("cartao", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="importacoes", to="cartoes.cartao")),
                ("conta", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="importacoes", to="contas.contabancaria")),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="importacoes", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "importação",
                "verbose_name_plural": "importações",
                "ordering": ["-criado_em"],
            },
        ),
    ]
