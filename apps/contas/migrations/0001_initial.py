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
    ]

    operations = [
        migrations.CreateModel(
            name="ContaBancaria",
            fields=[
                *_trilha(),
                ("banco", models.CharField(choices=[("nubank", "Nubank"), ("itau", "Itaú"), ("bradesco", "Bradesco"), ("banco_do_brasil", "Banco do Brasil"), ("caixa", "Caixa"), ("santander", "Santander"), ("inter", "Inter"), ("c6", "C6 Bank"), ("outro", "Outro banco")], max_length=30)),
                ("tipo", models.CharField(choices=[("corrente", "Conta corrente"), ("digital", "Conta digital"), ("poupanca", "Poupança")], max_length=10)),
                ("apelido", models.CharField(max_length=60)),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="contas_bancarias", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "conta bancária",
                "verbose_name_plural": "contas bancárias",
                "ordering": ["apelido", "criado_em"],
            },
        ),
    ]
