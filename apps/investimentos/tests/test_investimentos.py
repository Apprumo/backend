from datetime import date
from decimal import Decimal

from django.test import TestCase

from apps.financeiro.helpers.mes import formatar_mes, mes_atual
from apps.financeiro.tests.apoio import API, cliente_autenticado, criar_renda
from apps.investimentos.models import MovimentacaoInvestimento

URL = f"{API}/investimentos/"


class TesteInvestimentos(TestCase):
    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")
        self.mes = formatar_mes(mes_atual())
        criar_renda(
            self.cliente, valor="5000.00", tipo="extra", mes_referencia=self.mes
        )

    def _cadastrar(self, **campos):
        corpo = {
            "nome": "Tesouro Selic",
            "tipo": "tesouro",
            "instituicao": "Banco X",
            "valor_aplicado": "1000.00",
            "valor_atual": "1000.00",
            **campos,
        }
        return self.cliente.post(URL, corpo, format="json")

    def _resumo(self):
        return self.cliente.get(f"{API}/resumo-mes/", {"mes": self.mes}).data

    def test_cadastro_tira_do_saldo_do_mes(self):
        criado = self._cadastrar()
        self.assertEqual(criado.status_code, 201)
        self.assertEqual(Decimal(criado.data["resultado"]), Decimal("0.00"))
        self.assertEqual(len(criado.data["historico"]), 1)
        resumo = self._resumo()
        self.assertEqual(Decimal(resumo["investido_no_mes"]), Decimal("1000.00"))
        self.assertEqual(Decimal(resumo["saldo_atual"]), Decimal("4000.00"))

    def test_cadastro_sem_tirar_do_saldo_so_registra_a_posicao(self):
        criado = self._cadastrar(tira_do_saldo=False, valor_atual="1200.00")
        self.assertEqual(criado.status_code, 201)
        self.assertEqual(Decimal(criado.data["rentabilidade"]), Decimal("20.00"))
        self.assertEqual(len(criado.data["historico"]), 2)
        self.assertEqual(Decimal(self._resumo()["investido_no_mes"]), Decimal("0.00"))

    def test_recusa_aporte_acima_do_saldo(self):
        resposta = self._cadastrar(valor_aplicado="9000.00", valor_atual="9000.00")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("valor_aplicado", resposta.data["erros"])
        id_ = self._cadastrar().data["id"]
        aporte = self.cliente.post(
            f"{URL}{id_}/aportes/", {"valor": "4500.00"}, format="json"
        )
        self.assertEqual(aporte.status_code, 400)
        self.assertIn("valor", aporte.data["erros"])

    def test_aporte_resgate_e_atualizacao(self):
        id_ = self._cadastrar().data["id"]
        aporte = self.cliente.post(
            f"{URL}{id_}/aportes/", {"valor": "500.00"}, format="json"
        )
        self.assertEqual(Decimal(aporte.data["valor_aplicado"]), Decimal("1500.00"))
        marcado = self.cliente.post(
            f"{URL}{id_}/atualizacoes/", {"valor_atual": "1800.00"}, format="json"
        )
        self.assertEqual(Decimal(marcado.data["resultado"]), Decimal("300.00"))
        self.assertEqual(Decimal(self._resumo()["saldo_atual"]), Decimal("3500.00"))
        resgate = self.cliente.post(
            f"{URL}{id_}/resgates/", {"valor": "900.00"}, format="json"
        )
        self.assertEqual(Decimal(resgate.data["valor_atual"]), Decimal("900.00"))
        # Resgatou metade do atual: o aplicado cai pela metade.
        self.assertEqual(Decimal(resgate.data["valor_aplicado"]), Decimal("750.00"))
        self.assertEqual(Decimal(self._resumo()["saldo_atual"]), Decimal("4400.00"))
        acima = self.cliente.post(
            f"{URL}{id_}/resgates/", {"valor": "901.00"}, format="json"
        )
        self.assertEqual(acima.status_code, 400)

    def test_edicao_nao_muda_posicao(self):
        id_ = self._cadastrar().data["id"]
        resposta = self.cliente.patch(
            f"{URL}{id_}/", {"valor_atual": "10.00"}, format="json"
        )
        self.assertEqual(resposta.status_code, 400)
        editado = self.cliente.patch(
            f"{URL}{id_}/", {"instituicao": "Corretora Y"}, format="json"
        )
        self.assertEqual(editado.data["instituicao"], "Corretora Y")

    def test_encerrar_resgata_e_mantem_historico(self):
        id_ = self._cadastrar().data["id"]
        encerrado = self.cliente.post(f"{URL}{id_}/encerrar/")
        self.assertEqual(encerrado.status_code, 200)
        self.assertEqual(encerrado.data["status"], "encerrado")
        self.assertEqual(len(encerrado.data["historico"]), 2)
        self.assertEqual(Decimal(self._resumo()["saldo_atual"]), Decimal("5000.00"))
        self.assertEqual(self.cliente.get(URL).data["investimentos"], [])
        todos = self.cliente.get(URL, {"status": "todos"}).data["investimentos"]
        self.assertEqual(len(todos), 1)
        aporte = self.cliente.post(
            f"{URL}{id_}/aportes/", {"valor": "10.00"}, format="json"
        )
        self.assertEqual(aporte.status_code, 400)

    def test_excluir_desfaz_o_efeito_no_saldo(self):
        id_ = self._cadastrar().data["id"]
        self.assertEqual(self.cliente.delete(f"{URL}{id_}/").status_code, 200)
        self.assertEqual(Decimal(self._resumo()["saldo_atual"]), Decimal("5000.00"))
        self.assertTrue(
            MovimentacaoInvestimento.objects.filter(investimento_id=id_).exists()
        )
        self.assertEqual(self.cliente.get(f"{URL}{id_}/").status_code, 404)

    def test_recusa_data_no_futuro(self):
        resposta = self._cadastrar(data_aplicacao_inicial=date(2999, 1, 1).isoformat())
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("data_aplicacao_inicial", resposta.data["erros"])

    def test_outro_usuario_nao_ve_o_ativo(self):
        id_ = self._cadastrar().data["id"]
        outro = cliente_autenticado("bia@exemplo.com", nome="Bia")
        self.assertEqual(outro.get(f"{URL}{id_}/").status_code, 404)
        self.assertEqual(
            outro.post(f"{URL}{id_}/resgates/", {"valor": "1.00"}).status_code, 404
        )
        self.assertEqual(outro.get(URL).data["investimentos"], [])

    def test_ignora_usuario_no_body(self):
        outro = cliente_autenticado("bia@exemplo.com", nome="Bia")
        id_ = self._cadastrar(usuario="qualquer").data["id"]
        self.assertEqual(outro.get(f"{URL}{id_}/").status_code, 404)


class TesteDemonstrativo(TestCase):
    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")

    def _cadastrar(self, nome, tipo, instituicao, aplicado, atual):
        return self.cliente.post(
            URL,
            {
                "nome": nome,
                "tipo": tipo,
                "instituicao": instituicao,
                "valor_aplicado": aplicado,
                "valor_atual": atual,
                "tira_do_saldo": False,
            },
            format="json",
        )

    def test_vazio(self):
        dados = self.cliente.get(f"{URL}demonstrativo/").data
        self.assertEqual(Decimal(dados["totais"]["atual"]), Decimal("0.00"))
        self.assertEqual(Decimal(dados["totais"]["rentabilidade"]), Decimal("0.00"))
        self.assertEqual(dados["distribuicao"]["tipo"], [])

    def test_totais_rentabilidade_e_distribuicao(self):
        self._cadastrar("Tesouro", "tesouro", "Banco X", "1000.00", "1100.00")
        self._cadastrar("PETR4", "acao", "corretora y", "1000.00", "900.00")
        self._cadastrar("CDB", "renda_fixa", "Corretora Y ", "1000.00", "1000.00")
        dados = self.cliente.get(f"{URL}demonstrativo/").data
        totais = dados["totais"]
        self.assertEqual(Decimal(totais["aplicado"]), Decimal("3000.00"))
        self.assertEqual(Decimal(totais["atual"]), Decimal("3000.00"))
        self.assertEqual(Decimal(totais["resultado"]), Decimal("0.00"))
        petr = next(a for a in dados["ativos"] if a["nome"] == "PETR4")
        self.assertEqual(Decimal(petr["rentabilidade"]), Decimal("-10.00"))
        por_tipo = dados["distribuicao"]["tipo"]
        self.assertEqual(por_tipo[0]["chave"], "tesouro")
        soma = sum(Decimal(linha["percentual"]) for linha in por_tipo)
        self.assertEqual(soma, Decimal("100.00"))
        # Instituição agrupa sem diferença de maiúscula e espaço.
        self.assertEqual(len(dados["distribuicao"]["instituicao"]), 2)
