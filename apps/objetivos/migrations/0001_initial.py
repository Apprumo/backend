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
            name="Objetivo",
            fields=[
                *_trilha(),
                ("nome", models.CharField(max_length=80)),
                ("tipo", models.CharField(choices=[("objetivo", "Objetivo"), ("reserva_emergencia", "Reserva de emergência")], default="objetivo", max_length=20)),
                ("valor_alvo", models.DecimalField(blank=True, decimal_places=2, max_digits=14, null=True)),
                ("data_alvo", models.DateField(blank=True, null=True)),
                ("modelo_reserva", models.CharField(blank=True, choices=[("3", "3 meses (básica)"), ("6", "6 meses (a mais indicada)"), ("12", "12 meses (renda instável)"), ("personalizado", "Personalizar")], max_length=15, null=True)),
                ("meses_reserva", models.PositiveSmallIntegerField(blank=True, null=True)),
                ("valor_fixo_reserva", models.DecimalField(blank=True, decimal_places=2, max_digits=14, null=True)),
                ("descricao", models.TextField(blank=True, default="")),
                ("status", models.CharField(choices=[("ativo", "Ativo"), ("pausado", "Pausado"), ("concluido", "Concluído")], default="ativo", max_length=10)),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="objetivos", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "objetivo",
                "verbose_name_plural": "objetivos",
                "ordering": ["criado_em"],
                "constraints": [
                    models.UniqueConstraint(
                        condition=models.Q(("excluido", False), ("tipo", "reserva_emergencia")),
                        fields=("usuario",),
                        name="uma_reserva_por_usuario",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="MovimentacaoObjetivo",
            fields=[
                *_trilha(),
                ("tipo", models.CharField(choices=[("aporte", "Aporte"), ("resgate", "Resgate")], max_length=10)),
                ("valor", models.DecimalField(decimal_places=2, max_digits=14)),
                ("data", models.DateField()),
                ("origem", models.CharField(choices=[("manual", "Manual"), ("guardar_todo_mes", "Guardar todo mês"), ("exclusao", "Exclusão do objetivo")], default="manual", max_length=20)),
                ("objetivo", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="movimentacoes", to="objetivos.objetivo")),
            ],
            options={
                "verbose_name": "movimentação de objetivo",
                "verbose_name_plural": "movimentações de objetivo",
                "ordering": ["-data", "-criado_em"],
            },
        ),
        migrations.CreateModel(
            name="PlanoGuardar",
            fields=[
                *_trilha(),
                ("dia_lembrete", models.PositiveSmallIntegerField(default=5)),
                ("usuario", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="plano_guardar", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "plano de guardar todo mês",
                "verbose_name_plural": "planos de guardar todo mês",
            },
        ),
        migrations.CreateModel(
            name="ItemPlanoGuardar",
            fields=[
                *_trilha(),
                ("valor_planejado", models.DecimalField(decimal_places=2, max_digits=14)),
                ("objetivo", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="itens_plano", to="objetivos.objetivo")),
                ("plano", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="itens", to="objetivos.planoguardar")),
            ],
            options={
                "verbose_name": "item do plano de guardar",
                "verbose_name_plural": "itens do plano de guardar",
                "constraints": [
                    models.UniqueConstraint(
                        condition=models.Q(("excluido", False)),
                        fields=("plano", "objetivo"),
                        name="um_item_por_objetivo_no_plano",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="ConfirmacaoGuardar",
            fields=[
                *_trilha(),
                ("mes_referencia", models.DateField()),
                ("situacao", models.CharField(choices=[("pendente", "Pendente"), ("confirmado", "Confirmado"), ("outro_valor", "Enviei outro valor"), ("nao_enviado", "Não enviei")], max_length=15)),
                ("valor_planejado", models.DecimalField(decimal_places=2, max_digits=14)),
                ("valor_enviado", models.DecimalField(blank=True, decimal_places=2, max_digits=14, null=True)),
                ("movimentacao", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="+", to="objetivos.movimentacaoobjetivo")),
                ("objetivo", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="confirmacoes", to="objetivos.objetivo")),
            ],
            options={
                "verbose_name": "confirmação de guardar todo mês",
                "verbose_name_plural": "confirmações de guardar todo mês",
                "constraints": [
                    models.UniqueConstraint(
                        condition=models.Q(("excluido", False)),
                        fields=("objetivo", "mes_referencia"),
                        name="uma_confirmacao_por_objetivo_e_mes",
                    ),
                ],
            },
        ),
    ]
