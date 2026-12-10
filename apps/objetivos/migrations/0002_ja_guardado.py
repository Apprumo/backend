from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("objetivos", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="movimentacaoobjetivo",
            name="tira_do_saldo",
            field=models.BooleanField(default=True),
        ),
        migrations.AlterField(
            model_name="movimentacaoobjetivo",
            name="origem",
            field=models.CharField(choices=[("manual", "Manual"), ("guardar_todo_mes", "Guardar todo mês"), ("exclusao", "Exclusão do objetivo"), ("saldo_inicial", "Já guardado antes")], default="manual", max_length=20),
        ),
    ]
