from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("importacoes", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="importacao",
            name="tipo",
            field=models.CharField(choices=[("conta", "Extrato da conta"), ("fatura", "Fatura do cartão"), ("planilha", "Planilha")], max_length=10),
        ),
    ]
