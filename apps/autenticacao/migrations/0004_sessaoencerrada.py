import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("autenticacao", "0003_usuario_versao_sessao"),
    ]

    operations = [
        migrations.CreateModel(
            name="SessaoEncerrada",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("criado_em", models.DateTimeField(auto_now_add=True)),
                ("atualizado_em", models.DateTimeField(blank=True, null=True)),
                ("excluido", models.BooleanField(default=False)),
                ("excluido_em", models.DateTimeField(blank=True, null=True)),
                ("sessao", models.UUIDField(unique=True)),
                ("atualizado_por", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="%(app_label)s_%(class)s_atualizados", to=settings.AUTH_USER_MODEL)),
                ("criado_por", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="%(app_label)s_%(class)s_criados", to=settings.AUTH_USER_MODEL)),
                ("excluido_por", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="%(app_label)s_%(class)s_excluidos", to=settings.AUTH_USER_MODEL)),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="sessoes_encerradas", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "sessão encerrada",
                "verbose_name_plural": "sessões encerradas",
            },
        ),
    ]
