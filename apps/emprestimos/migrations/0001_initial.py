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
        ("amigos", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Emprestimo",
            fields=[
                *_trilha(),
                ("tipo", models.CharField(choices=[("concedido", "Concedido"), ("tomado", "Tomado")], max_length=10)),
                ("nome_contato", models.CharField(blank=True, default="", max_length=80)),
                ("valor_total", models.DecimalField(decimal_places=2, max_digits=14)),
                ("data", models.DateField()),
                ("data_prevista_devolucao", models.DateField(blank=True, null=True)),
                ("observacao", models.TextField(blank=True, default="")),
                ("finalizado", models.BooleanField(default=False)),
                ("finalizado_em", models.DateTimeField(blank=True, null=True)),
                ("amizade", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="emprestimos", to="amigos.amizade")),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="emprestimos", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "empréstimo",
                "verbose_name_plural": "empréstimos",
                "ordering": ["-data", "-criado_em"],
            },
        ),
        migrations.CreateModel(
            name="Parcela",
            fields=[
                *_trilha(),
                ("numero", models.PositiveSmallIntegerField()),
                ("valor_acordado", models.DecimalField(decimal_places=2, max_digits=14)),
                ("valor_pago", models.DecimalField(decimal_places=2, default=0, max_digits=14)),
                ("paga", models.BooleanField(default=False)),
                ("paga_em", models.DateField(blank=True, null=True)),
                ("emprestimo", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="parcelas", to="emprestimos.emprestimo")),
            ],
            options={
                "verbose_name": "parcela de empréstimo",
                "verbose_name_plural": "parcelas de empréstimo",
                "ordering": ["emprestimo", "numero"],
            },
        ),
        migrations.CreateModel(
            name="Devolucao",
            fields=[
                *_trilha(),
                ("valor", models.DecimalField(decimal_places=2, max_digits=14)),
                ("data", models.DateField()),
                ("emprestimo", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="devolucoes", to="emprestimos.emprestimo")),
            ],
            options={
                "verbose_name": "devolução",
                "verbose_name_plural": "devoluções",
                "ordering": ["data", "criado_em"],
            },
        ),
        migrations.AddConstraint(
            model_name="parcela",
            constraint=models.UniqueConstraint(condition=models.Q(("excluido", False)), fields=("emprestimo", "numero"), name="parcela_emprestimo_unica_por_numero"),
        ),
    ]
