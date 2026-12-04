import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("cartoes", "0001_initial"),
        ("financeiro", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="despesa",
            name="forma_pagamento",
            field=models.CharField(choices=[("a_vista", "À vista"), ("conta_a_pagar", "Conta a pagar"), ("cartao", "No cartão"), ("parcelado", "Parcelado")], max_length=20),
        ),
        migrations.AddField(
            model_name="despesa",
            name="cartao",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="despesas", to="cartoes.cartao"),
        ),
        migrations.AddField(
            model_name="despesa",
            name="numero_parcelas",
            field=models.PositiveSmallIntegerField(blank=True, null=True),
        ),
    ]
