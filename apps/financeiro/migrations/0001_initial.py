import uuid

import django.db.models.deletion
import django.db.models.functions.text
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
            name="Categoria",
            fields=[
                *_trilha(),
                ("nome", models.CharField(max_length=80)),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="categorias", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "categoria",
                "verbose_name_plural": "categorias",
                "ordering": ["nome"],
                "constraints": [
                    models.UniqueConstraint(
                        django.db.models.functions.text.Lower("nome"),
                        models.F("usuario"),
                        condition=models.Q(("excluido", False)),
                        name="categoria_nome_unico_por_usuario",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="Despesa",
            fields=[
                *_trilha(),
                ("descricao", models.CharField(max_length=120)),
                ("observacao", models.TextField(blank=True, default="")),
                ("valor", models.DecimalField(decimal_places=2, max_digits=14)),
                ("forma_pagamento", models.CharField(choices=[("a_vista", "À vista"), ("conta_a_pagar", "Conta a pagar")], max_length=20)),
                ("repeticao", models.CharField(choices=[("variavel", "Só desta vez"), ("fixa", "Fixa, todo mês")], default="variavel", max_length=10)),
                ("data", models.DateField()),
                ("encerrada_em", models.DateField(blank=True, null=True)),
                ("categoria", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="despesas", to="financeiro.categoria")),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="despesas", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "despesa",
                "verbose_name_plural": "despesas",
                "ordering": ["data", "criado_em"],
            },
        ),
        migrations.CreateModel(
            name="PagamentoDespesa",
            fields=[
                *_trilha(),
                ("mes_referencia", models.DateField()),
                ("despesa", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="pagamentos", to="financeiro.despesa")),
            ],
            options={
                "verbose_name": "pagamento de despesa",
                "verbose_name_plural": "pagamentos de despesa",
                "constraints": [
                    models.UniqueConstraint(
                        condition=models.Q(("excluido", False)),
                        fields=("despesa", "mes_referencia"),
                        name="pagamento_unico_por_despesa_e_mes",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="Renda",
            fields=[
                *_trilha(),
                ("descricao", models.CharField(max_length=120)),
                ("valor", models.DecimalField(decimal_places=2, max_digits=14)),
                ("tipo", models.CharField(choices=[("fixa", "Fixa"), ("extra", "Extra")], max_length=10)),
                ("mes_referencia", models.DateField()),
                ("encerrada_em", models.DateField(blank=True, null=True)),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="rendas", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "renda",
                "verbose_name_plural": "rendas",
                "ordering": ["mes_referencia", "criado_em"],
            },
        ),
    ]
