from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("autenticacao", "0005_preferencias"),
    ]

    operations = [
        migrations.AddField(
            model_name="usuario",
            name="foto",
            field=models.ImageField(blank=True, null=True, upload_to="perfis/"),
        ),
    ]
