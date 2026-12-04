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
            name="Investimento",
            fields=[
                *_trilha(),
                ("nome", models.CharField(max_length=80)),
                ("tipo", models.CharField(choices=[("renda_fixa", "Renda fixa"), ("acao", "Ações"), ("fii", "Fundos imobiliários"), ("tesouro", "Tesouro Direto"), ("cripto", "Cripto"), ("fundo", "Fundos"), ("outro", "Outros")], max_length=20)),
                ("instituicao", models.CharField(max_length=80)),
                ("valor_aplicado", models.DecimalField(decimal_places=2, max_digits=14)),
                ("valor_atual", models.DecimalField(decimal_places=2, max_digits=14)),
                ("quantidade", models.DecimalField(blank=True, decimal_places=8, max_digits=18, null=True)),
                ("data_aplicacao_inicial", models.DateField(blank=True, null=True)),
                ("observacao", models.TextField(blank=True, default="")),
                ("status", models.CharField(choices=[("ativo", "Ativo"), ("encerrado", "Encerrado")], default="ativo", max_length=10)),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="investimentos", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "investimento",
                "verbose_name_plural": "investimentos",
                "ordering": ["nome", "criado_em"],
            },
        ),
        migrations.CreateModel(
            name="MovimentacaoInvestimento",
            fields=[
                *_trilha(),
                ("tipo", models.CharField(choices=[("aporte", "Aporte"), ("resgate", "Resgate"), ("atualizacao_valor", "Atualização de valor")], max_length=20)),
                ("valor", models.DecimalField(decimal_places=2, max_digits=14)),
                ("data", models.DateField()),
                ("tira_do_saldo", models.BooleanField(default=False)),
                ("investimento", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="movimentacoes", to="investimentos.investimento")),
            ],
            options={
                "verbose_name": "movimentação de investimento",
                "verbose_name_plural": "movimentações de investimento",
                "ordering": ["-data", "-criado_em"],
            },
        ),
    ]
