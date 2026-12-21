from rest_framework import serializers

from apps.notificacoes.models import Notificacao


class NotificacaoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notificacao
        fields = ["id", "tipo", "mensagem", "rota", "lida", "lida_em", "criado_em"]
        read_only_fields = fields
