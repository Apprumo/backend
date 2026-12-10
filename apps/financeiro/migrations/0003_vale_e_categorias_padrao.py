from django.conf import settings
from django.db import migrations, models

from apps.financeiro.helpers.categorias_padrao import criar_categorias_padrao


def categorias_para_quem_ja_tem_conta(apps, schema_editor):
    Usuario = apps.get_model(*settings.AUTH_USER_MODEL.split("."))
    Categoria = apps.get_model("financeiro", "Categoria")
    for usuario in Usuario.objects.all():
        criar_categorias_padrao(usuario, Categoria)


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("financeiro", "0002_despesa_no_cartao"),
    ]

    operations = [
        migrations.AlterField(
            model_name="despesa",
            name="forma_pagamento",
            field=models.CharField(choices=[("a_vista", "À vista"), ("conta_a_pagar", "Conta a pagar"), ("cartao", "No cartão"), ("parcelado", "Parcelado"), ("vale", "No vale")], max_length=20),
        ),
        migrations.AddField(
            model_name="renda",
            name="no_vale",
            field=models.BooleanField(default=False),
        ),
        migrations.RunPython(
            categorias_para_quem_ja_tem_conta, migrations.RunPython.noop
        ),
    ]
