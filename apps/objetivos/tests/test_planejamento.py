from decimal import Decimal

from django.test import TestCase

from apps.financeiro.helpers.mes import formatar_mes, mes_atual, somar_meses
from apps.financeiro.tests.apoio import API, cliente_autenticado, criar_renda
from apps.objetivos.models import MovimentacaoObjetivo

URL = f"{API}/objetivos/"


def daqui_a(meses):
    return formatar_mes(somar_meses(mes_atual(), meses))


class TestePlanejamento(TestCase):
    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")
        criar_renda(
            self.cliente, valor="1000.00", tipo="extra", mes_referencia=daqui_a(0)
        )
        self.objetivo = self.cliente.post(
            URL,
            {"nome": "Viagem", "valor_alvo": "1200.00", "data_alvo": daqui_a(4)},
            format="json",
        ).data["id"]

    def _guardado(self):
        return Decimal(self.cliente.get(f"{URL}{self.objetivo}/").data["guardado"])

    def test_simula_sem_salvar(self):
        resposta = self.cliente.post(
            f"{URL}simular/",
            {"itens": [{"objetivo": self.objetivo, "percentual": "30"}]},
            format="json",
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(Decimal(resposta.data["renda"]), Decimal("1000.00"))
        linha = resposta.data["itens"][0]
        self.assertEqual(Decimal(linha["valor_mes"]), Decimal("300.00"))
        self.assertEqual(linha["termina_em"], daqui_a(4))
        self.assertTrue(linha["no_prazo"])
        self.assertFalse(resposta.data["passa_da_sobra"])
        self.assertFalse(MovimentacaoObjetivo.objects.exists())

    def test_simulador_recusa_mais_de_100_por_cento(self):
        resposta = self.cliente.post(
            f"{URL}simular/",
            {"itens": [{"objetivo": self.objetivo, "percentual": "101"}]},
            format="json",
        )
        self.assertEqual(resposta.status_code, 400)

    def test_guardar_todo_mes_so_vira_aporte_quando_confirmado(self):
        plano = self.cliente.patch(
            f"{URL}guardar-todo-mes/",
            {
                "dia_lembrete": 10,
                "itens": [{"objetivo": self.objetivo, "valor_planejado": "200.00"}],
            },
            format="json",
        )
        self.assertEqual(plano.status_code, 200)
        self.assertEqual(plano.data["dia_lembrete"], 10)

        pendentes = self.cliente.get(
            f"{URL}guardar-todo-mes/confirmacoes/", {"mes": daqui_a(0)}
        )
        self.assertEqual(pendentes.data["confirmacoes"][0]["situacao"], "pendente")
        self.assertEqual(self._guardado(), Decimal("0.00"))

        url = f"{URL}guardar-todo-mes/confirmacoes/"
        corpo = {"objetivo": self.objetivo, "mes": daqui_a(0)}
        self.cliente.post(url, {**corpo, "situacao": "confirmado"}, format="json")
        self.assertEqual(self._guardado(), Decimal("200.00"))

        corrigida = self.cliente.post(
            url,
            {**corpo, "situacao": "outro_valor", "valor_enviado": "150.00"},
            format="json",
        )
        self.assertEqual(corrigida.status_code, 200)
        self.assertEqual(self._guardado(), Decimal("150.00"))

        self.cliente.post(url, {**corpo, "situacao": "nao_enviado"}, format="json")
        self.assertEqual(self._guardado(), Decimal("0.00"))

    def test_outro_valor_exige_valor(self):
        resposta = self.cliente.post(
            f"{URL}guardar-todo-mes/confirmacoes/",
            {"objetivo": self.objetivo, "mes": daqui_a(0), "situacao": "outro_valor"},
            format="json",
        )
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("valor_enviado", resposta.data["erros"])

    def test_nao_usa_objetivo_de_outro_usuario(self):
        outro = cliente_autenticado("bia@exemplo.com", "Bia")
        plano = outro.patch(
            f"{URL}guardar-todo-mes/",
            {"itens": [{"objetivo": self.objetivo, "valor_planejado": "10.00"}]},
            format="json",
        )
        self.assertEqual(plano.status_code, 400)
        simulacao = outro.post(
            f"{URL}simular/",
            {"itens": [{"objetivo": self.objetivo, "percentual": "10"}]},
            format="json",
        )
        self.assertEqual(simulacao.status_code, 400)
        confirmacao = outro.post(
            f"{URL}guardar-todo-mes/confirmacoes/",
            {"objetivo": self.objetivo, "mes": daqui_a(0), "situacao": "confirmado"},
            format="json",
        )
        self.assertEqual(confirmacao.status_code, 404)
