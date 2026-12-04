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
            name="Cartao",
            fields=[
                *_trilha(),
                ("nome", models.CharField(max_length=80)),
                ("final", models.CharField(blank=True, max_length=4, null=True)),
                ("limite", models.DecimalField(decimal_places=2, max_digits=14)),
                ("dia_fechamento", models.PositiveSmallIntegerField()),
                ("dia_vencimento", models.PositiveSmallIntegerField()),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="cartoes", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "cartão",
                "verbose_name_plural": "cartões",
                "ordering": ["nome"],
            },
        ),
        migrations.CreateModel(
            name="PagamentoFatura",
            fields=[
                *_trilha(),
                ("mes_referencia", models.DateField()),
                ("cartao", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="pagamentos_fatura", to="cartoes.cartao")),
            ],
            options={
                "verbose_name": "pagamento de fatura",
                "verbose_name_plural": "pagamentos de fatura",
                "constraints": [
                    models.UniqueConstraint(
                        condition=models.Q(("excluido", False)),
                        fields=("cartao", "mes_referencia"),
                        name="pagamento_unico_por_cartao_e_mes",
                    ),
                ],
            },
        ),
    ]
