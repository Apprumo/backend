from decimal import Decimal

from django.test import TestCase

from apps.financeiro.helpers.mes import formatar_mes, mes_atual, somar_meses
from apps.financeiro.tests.apoio import (
    API,
    cliente_autenticado,
    criar_categoria,
    criar_despesa,
    criar_renda,
)
from apps.objetivos.models import MovimentacaoObjetivo

URL = f"{API}/objetivos/"


def daqui_a(meses):
    return formatar_mes(somar_meses(mes_atual(), meses))


class TesteObjetivos(TestCase):
    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")
        criar_renda(
            self.cliente, valor="1000.00", tipo="extra", mes_referencia=daqui_a(0)
        )

    def _criar(self, **campos):
        corpo = {
            "nome": "Viagem",
            "valor_alvo": "1200.00",
            "data_alvo": daqui_a(4),
            **campos,
        }
        return self.cliente.post(URL, corpo, format="json")

    def _resumo(self):
        return self.cliente.get(f"{API}/resumo-mes/", {"mes": daqui_a(0)}).data

    def test_cria_e_mostra_a_media_por_mes(self):
        criado = self._criar()
        self.assertEqual(criado.status_code, 201)
        self.assertEqual(Decimal(criado.data["media_mensal"]), Decimal("300.00"))
        self.assertEqual(criado.data["meses_restantes"], 4)
        self.assertEqual(Decimal(criado.data["progresso"]), Decimal("0.0"))
        lista = self.cliente.get(URL).data["objetivos"]
        self.assertEqual(lista[0]["nome"], "Viagem")

    def test_previa_da_media_antes_de_salvar(self):
        resposta = self.cliente.get(
            f"{URL}media/", {"valor_alvo": "1200.00", "data_alvo": daqui_a(4)}
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(Decimal(resposta.data["media_mensal"]), Decimal("300.00"))

    def test_recusa_data_alvo_neste_mes_e_alvo_zero(self):
        resposta = self._criar(data_alvo=daqui_a(0), valor_alvo="0.00")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("data_alvo", resposta.data["erros"])
        self.assertIn("valor_alvo", resposta.data["erros"])

    def test_aporte_sai_do_saldo_e_nao_passa_do_disponivel(self):
        id_objetivo = self._criar().data["id"]
        aporte = self.cliente.post(
            f"{URL}{id_objetivo}/aportes/", {"valor": "300.00"}, format="json"
        )
        self.assertEqual(aporte.status_code, 200)
        self.assertEqual(Decimal(aporte.data["guardado"]), Decimal("300.00"))
        self.assertEqual(Decimal(aporte.data["media_mensal"]), Decimal("225.00"))
        resumo = self._resumo()
        self.assertEqual(Decimal(resumo["guardado_no_mes"]), Decimal("300.00"))
        self.assertEqual(Decimal(resumo["saldo_atual"]), Decimal("700.00"))

        demais = self.cliente.post(
            f"{URL}{id_objetivo}/aportes/", {"valor": "700.01"}, format="json"
        )
        self.assertEqual(demais.status_code, 400)
        self.assertIn("valor", demais.data["erros"])

    def test_resgate_nao_passa_do_guardado(self):
        id_objetivo = self._criar().data["id"]
        self.cliente.post(
            f"{URL}{id_objetivo}/aportes/", {"valor": "100.00"}, format="json"
        )
        demais = self.cliente.post(
            f"{URL}{id_objetivo}/resgates/", {"valor": "100.01"}, format="json"
        )
        self.assertEqual(demais.status_code, 400)
        resgate = self.cliente.post(
            f"{URL}{id_objetivo}/resgates/", {"valor": "40.00"}, format="json"
        )
        self.assertEqual(Decimal(resgate.data["guardado"]), Decimal("60.00"))
        self.assertEqual(len(resgate.data["historico"]), 2)

    def test_fica_concluido_quando_alcanca_o_alvo(self):
        id_objetivo = self._criar(valor_alvo="500.00").data["id"]
        resposta = self.cliente.post(
            f"{URL}{id_objetivo}/aportes/", {"valor": "500.00"}, format="json"
        )
        self.assertEqual(resposta.data["status"], "concluido")
        self.assertEqual(Decimal(resposta.data["progresso"]), Decimal("100.0"))

    def test_excluir_devolve_o_guardado_e_mantem_o_historico(self):
        id_objetivo = self._criar().data["id"]
        self.cliente.post(
            f"{URL}{id_objetivo}/aportes/", {"valor": "300.00"}, format="json"
        )
        excluido = self.cliente.delete(f"{URL}{id_objetivo}/")
        self.assertEqual(excluido.status_code, 200)
        self.assertEqual(Decimal(self._resumo()["guardado_no_mes"]), Decimal("0.00"))
        self.assertEqual(
            MovimentacaoObjetivo.objects.filter(objetivo_id=id_objetivo).count(), 2
        )
        self.assertEqual(self.cliente.get(URL).data["objetivos"], [])

    def test_usuario_nao_acessa_objetivo_de_outro(self):
        id_objetivo = self._criar().data["id"]
        outro = cliente_autenticado("bia@exemplo.com", "Bia")
        self.assertEqual(outro.get(f"{URL}{id_objetivo}/").status_code, 404)
        self.assertEqual(
            outro.patch(
                f"{URL}{id_objetivo}/", {"nome": "Minha"}, format="json"
            ).status_code,
            404,
        )
        self.assertEqual(
            outro.post(
                f"{URL}{id_objetivo}/aportes/", {"valor": "1.00"}, format="json"
            ).status_code,
            404,
        )
        self.assertEqual(outro.delete(f"{URL}{id_objetivo}/").status_code, 404)
        self.assertEqual(outro.get(URL).data["objetivos"], [])


class TesteReserva(TestCase):
    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")
        categoria = criar_categoria(self.cliente, "Casa")
        criar_despesa(
            self.cliente,
            categoria,
            valor="500.00",
            forma_pagamento="conta_a_pagar",
            repeticao="fixa",
            data=f"{daqui_a(0)}-01",
        )

    def test_alvo_acompanha_os_gastos_fixos(self):
        criada = self.cliente.post(
            URL,
            {"tipo": "reserva_emergencia", "modelo_reserva": "6"},
            format="json",
        )
        self.assertEqual(criada.status_code, 201)
        self.assertEqual(criada.data["nome"], "Reserva de emergência")
        self.assertEqual(Decimal(criada.data["valor_alvo"]), Decimal("3000.00"))
        self.assertIsNone(criada.data["media_mensal"])

    def test_so_uma_reserva_por_usuario(self):
        corpo = {"tipo": "reserva_emergencia", "modelo_reserva": "3"}
        self.cliente.post(URL, corpo, format="json")
        segunda = self.cliente.post(URL, corpo, format="json")
        self.assertEqual(segunda.status_code, 400)

    def test_personalizado_vale_o_maior(self):
        resposta = self.cliente.get(
            f"{URL}reserva/alvo/",
            {"modelo": "personalizado", "meses": 2, "valor_fixo": "5000.00"},
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(
            Decimal(resposta.data["gastos_fixos_atuais"]), Decimal("500.00")
        )
        self.assertEqual(Decimal(resposta.data["valor_alvo"]), Decimal("5000.00"))
        self.assertFalse(resposta.data["ja_existe"])

    def test_personalizado_sem_meses_nem_valor(self):
        resposta = self.cliente.post(
            URL,
            {"tipo": "reserva_emergencia", "modelo_reserva": "personalizado"},
            format="json",
        )
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("meses_reserva", resposta.data["erros"])


class TesteJaGuardado(TestCase):
    """Dinheiro guardado antes de usar o app não sai do saldo do mês."""

    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")

    def test_reserva_com_valor_ja_guardado_sem_renda(self):
        criada = self.cliente.post(
            URL,
            {
                "tipo": "reserva_emergencia",
                "modelo_reserva": "6",
                "ja_guardado": "4000.00",
            },
            format="json",
        )
        self.assertEqual(criada.status_code, 201)
        self.assertEqual(Decimal(criada.data["guardado"]), Decimal("4000.00"))
        resumo = self.cliente.get(f"{API}/resumo-mes/", {"mes": daqui_a(0)}).data
        self.assertEqual(Decimal(resumo["guardado_no_mes"]), Decimal("0.00"))
        self.assertEqual(Decimal(resumo["saldo_atual"]), Decimal("0.00"))

    def test_guardar_marcando_que_ja_estava_guardado(self):
        id_ = self.cliente.post(
            URL,
            {"nome": "Viagem", "valor_alvo": "5000.00", "data_alvo": daqui_a(6)},
            format="json",
        ).data["id"]
        sem_saldo = self.cliente.post(
            f"{URL}{id_}/aportes/", {"valor": "1000.00"}, format="json"
        )
        self.assertEqual(sem_saldo.status_code, 400)
        antes = self.cliente.post(
            f"{URL}{id_}/aportes/",
            {"valor": "1000.00", "tira_do_saldo": False},
            format="json",
        )
        self.assertEqual(antes.status_code, 200)
        self.assertEqual(antes.data["historico"][0]["origem"], "saldo_inicial")

    def test_reserva_conta_gastos_fixos_pagos_no_vale(self):
        categoria = criar_categoria(self.cliente, "Mercado")
        criar_despesa(
            self.cliente,
            categoria,
            valor="600.00",
            forma_pagamento="vale",
            repeticao="fixa",
            data=f"{daqui_a(0)}-01",
        )
        alvo = self.cliente.get(f"{URL}reserva/alvo/", {"modelo": "3"}).data
        self.assertEqual(Decimal(alvo["gastos_fixos_atuais"]), Decimal("600.00"))
        self.assertEqual(Decimal(alvo["valor_alvo"]), Decimal("1800.00"))
