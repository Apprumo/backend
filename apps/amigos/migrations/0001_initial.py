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
        ("financeiro", "0002_despesa_no_cartao"),
    ]

    operations = [
        migrations.CreateModel(
            name="Amizade",
            fields=[
                *_trilha(),
                ("email_convidado", models.EmailField(max_length=254)),
                ("situacao", models.CharField(choices=[("pendente", "Pendente"), ("aceita", "Aceita"), ("recusada", "Recusada"), ("cancelada", "Cancelada"), ("removida", "Removida")], default="pendente", max_length=10)),
                ("respondido_em", models.DateTimeField(blank=True, null=True)),
                ("convidado", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="amizades_recebidas", to=settings.AUTH_USER_MODEL)),
                ("solicitante", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="amizades_enviadas", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "amizade",
                "verbose_name_plural": "amizades",
                "ordering": ["criado_em"],
            },
        ),
        migrations.CreateModel(
            name="Compartilhamento",
            fields=[
                *_trilha(),
                ("divisao", models.CharField(choices=[("igual", "Partes iguais"), ("renda", "% da renda"), ("valor", "Valor de cada um"), ("amigo", "Compra do amigo")], max_length=10)),
                ("despesa", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="compartilhamento", to="financeiro.despesa")),
            ],
            options={
                "verbose_name": "compartilhamento",
                "verbose_name_plural": "compartilhamentos",
            },
        ),
        migrations.CreateModel(
            name="Participacao",
            fields=[
                *_trilha(),
                ("valor_parte", models.DecimalField(decimal_places=2, max_digits=14)),
                ("percentual", models.DecimalField(blank=True, decimal_places=2, max_digits=5, null=True)),
                ("situacao", models.CharField(choices=[("aguardando", "Aguardando reconhecer"), ("reconhecida", "Reconhecida"), ("nao_reconhecida", "Não reconhecida"), ("cancelada", "Cancelada")], default="aguardando", max_length=20)),
                ("respondido_em", models.DateTimeField(blank=True, null=True)),
                ("lembrete_enviado_em", models.DateTimeField(blank=True, null=True)),
                ("valor_acertado", models.DecimalField(decimal_places=2, default=0, max_digits=14)),
                ("amizade", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="participacoes", to="amigos.amizade")),
                ("categoria_participante", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="participacoes", to="financeiro.categoria")),
                ("compartilhamento", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="participacoes", to="amigos.compartilhamento")),
                ("participante", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="participacoes", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "participação",
                "verbose_name_plural": "participações",
                "ordering": ["criado_em"],
            },
        ),
        migrations.CreateModel(
            name="Acerto",
            fields=[
                *_trilha(),
                ("valor", models.DecimalField(decimal_places=2, max_digits=14)),
                ("data", models.DateField()),
                ("amizade", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="acertos", to="amigos.amizade")),
                ("credor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="acertos_recebidos", to=settings.AUTH_USER_MODEL)),
                ("devedor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="acertos_pagos", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "acerto",
                "verbose_name_plural": "acertos",
                "ordering": ["-data", "-criado_em"],
            },
        ),
    ]
