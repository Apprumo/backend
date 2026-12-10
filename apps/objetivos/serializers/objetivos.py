from decimal import Decimal

from rest_framework import serializers

from apps.financeiro.helpers.mes import mes_atual
from apps.financeiro.serializers.campo_mes import CampoMes
from apps.objetivos.enums.tipos import ModeloReserva, StatusObjetivo, TipoObjetivo
from apps.objetivos.models import Objetivo

MINIMO_MESES_RESERVA = 1
MAXIMO_MESES_RESERVA = 36
NOME_RESERVA = "Reserva de emergência"


class ObjetivoSerializer(serializers.ModelSerializer):
    """Criar e editar. Guardado, alvo da reserva e média vêm de `services/calculos`."""

    nome = serializers.CharField(max_length=80, required=False, allow_blank=True)
    data_alvo = CampoMes(required=False, allow_null=True)
    status = serializers.ChoiceField(
        choices=[StatusObjetivo.ATIVO, StatusObjetivo.PAUSADO],
        required=False,
    )
    meses_reserva = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=MINIMO_MESES_RESERVA,
        max_value=MAXIMO_MESES_RESERVA,
    )
    descricao = serializers.CharField(max_length=500, required=False, allow_blank=True)
    # Só na criação: quanto já estava guardado antes de usar o app.
    ja_guardado = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        required=False,
        allow_null=True,
        write_only=True,
    )

    class Meta:
        model = Objetivo
        fields = [
            "nome",
            "tipo",
            "valor_alvo",
            "data_alvo",
            "modelo_reserva",
            "meses_reserva",
            "valor_fixo_reserva",
            "descricao",
            "status",
            "ja_guardado",
        ]

    def _atual(self, attrs, campo):
        if campo in attrs:
            return attrs[campo]
        return getattr(self.instance, campo, None) if self.instance else None

    def validate_valor_alvo(self, valor):
        if valor is not None and valor <= Decimal("0"):
            raise serializers.ValidationError(
                "O valor alvo precisa ser maior que zero."
            )
        return valor

    def validate_valor_fixo_reserva(self, valor):
        if valor is not None and valor <= Decimal("0"):
            raise serializers.ValidationError(
                "O valor fixo precisa ser maior que zero."
            )
        return valor

    def validate_data_alvo(self, valor):
        if valor is not None and valor <= mes_atual():
            raise serializers.ValidationError(
                "A data alvo precisa ser depois deste mês."
            )
        return valor

    def validate_ja_guardado(self, valor):
        if valor is not None and valor < Decimal("0"):
            raise serializers.ValidationError("O valor não pode ser negativo.")
        return valor

    def validate(self, attrs):
        if self.instance is not None:
            attrs.pop("ja_guardado", None)  # depois de criado, use "Guardar"
        if self.instance is not None and "tipo" in attrs:
            if attrs["tipo"] != self.instance.tipo:
                raise serializers.ValidationError({"tipo": "O tipo não pode mudar."})
        tipo = self._atual(attrs, "tipo") or TipoObjetivo.OBJETIVO
        nome = " ".join((self._atual(attrs, "nome") or "").split())
        if tipo == TipoObjetivo.OBJETIVO:
            return self._validar_objetivo(attrs, nome)
        return self._validar_reserva(attrs, nome)

    def _validar_objetivo(self, attrs, nome):
        if not nome:
            raise serializers.ValidationError({"nome": "Informe o nome do objetivo."})
        if self._atual(attrs, "valor_alvo") is None:
            raise serializers.ValidationError({"valor_alvo": "Informe o valor alvo."})
        if self._atual(attrs, "data_alvo") is None:
            raise serializers.ValidationError({"data_alvo": "Informe a data alvo."})
        attrs["nome"] = nome
        attrs["modelo_reserva"] = None
        attrs["meses_reserva"] = None
        attrs["valor_fixo_reserva"] = None
        return attrs

    def _validar_reserva(self, attrs, nome):
        modelo = self._atual(attrs, "modelo_reserva")
        if modelo is None:
            raise serializers.ValidationError(
                {"modelo_reserva": "Escolha o modelo da reserva."}
            )
        if modelo == ModeloReserva.PERSONALIZADO:
            meses = self._atual(attrs, "meses_reserva")
            fixo = self._atual(attrs, "valor_fixo_reserva")
            if not meses and not fixo:
                raise serializers.ValidationError(
                    {
                        "meses_reserva": (
                            "Informe os meses de gastos, um valor fixo ou os dois."
                        )
                    }
                )
        else:
            attrs["meses_reserva"] = None
            attrs["valor_fixo_reserva"] = None
        if self.instance is None:
            usuario = self.context["request"].user
            if Objetivo.objects.filter(
                usuario=usuario, tipo=TipoObjetivo.RESERVA_EMERGENCIA
            ).exists():
                raise serializers.ValidationError(
                    {"tipo": "Você já tem uma reserva de emergência."}
                )
        attrs["nome"] = nome or NOME_RESERVA
        attrs["valor_alvo"] = None
        return attrs


class ObjetivoDetalheSerializer(serializers.Serializer):
    """Saída de `services.calculos.detalhar`. Somente leitura."""

    id = serializers.UUIDField()
    nome = serializers.CharField()
    tipo = serializers.CharField()
    descricao = serializers.CharField()
    valor_alvo = serializers.DecimalField(max_digits=16, decimal_places=2)
    data_alvo = CampoMes(allow_null=True)
    modelo_reserva = serializers.CharField(allow_null=True)
    meses_reserva = serializers.IntegerField(allow_null=True)
    valor_fixo_reserva = serializers.DecimalField(
        max_digits=14, decimal_places=2, allow_null=True
    )
    status = serializers.CharField()
    guardado = serializers.DecimalField(max_digits=16, decimal_places=2)
    falta = serializers.DecimalField(max_digits=16, decimal_places=2)
    progresso = serializers.DecimalField(max_digits=5, decimal_places=1)
    media_mensal = serializers.DecimalField(
        max_digits=16, decimal_places=2, allow_null=True
    )
    meses_restantes = serializers.IntegerField(allow_null=True)
    valor_planejado_mes = serializers.DecimalField(
        max_digits=14, decimal_places=2, allow_null=True
    )
    previsao_conclusao = serializers.CharField(allow_null=True)
    criado_em = serializers.DateTimeField()


class MovimentacaoSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    tipo = serializers.CharField()
    valor = serializers.DecimalField(max_digits=14, decimal_places=2)
    data = serializers.DateField()
    origem = serializers.CharField()


class ValorSerializer(serializers.Serializer):
    """Body de aporte e resgate. `tira_do_saldo` falso: já estava guardado antes."""

    valor = serializers.DecimalField(max_digits=14, decimal_places=2)
    data = serializers.DateField(required=False)
    tira_do_saldo = serializers.BooleanField(required=False, default=True)

    def validate_valor(self, valor):
        if valor <= Decimal("0"):
            raise serializers.ValidationError("O valor precisa ser maior que zero.")
        return valor


class PreviaMediaSerializer(serializers.Serializer):
    """Query de `GET /objetivos/media/`: média antes de salvar."""

    valor_alvo = serializers.DecimalField(max_digits=14, decimal_places=2)
    data_alvo = CampoMes()


class AlvoReservaSerializer(serializers.Serializer):
    """Query de `GET /objetivos/reserva/alvo/`."""

    modelo = serializers.ChoiceField(choices=ModeloReserva.choices)
    meses = serializers.IntegerField(
        required=False,
        min_value=MINIMO_MESES_RESERVA,
        max_value=MAXIMO_MESES_RESERVA,
    )
    valor_fixo = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False
    )
