from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("autenticacao", "0002_excluido_e_remove_auditoria"),
    ]

    operations = [
        migrations.AddField(
            model_name="usuario",
            name="versao_sessao",
            field=models.PositiveIntegerField(default=0, editable=False),
        ),
    ]
