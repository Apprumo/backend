from decimal import Decimal

from django.test import TestCase

from apps.financeiro.helpers.mes import formatar_mes, mes_atual
from apps.financeiro.tests.apoio import (
    API,
    cliente_autenticado,
    criar_cartao,
    criar_categoria,
    criar_despesa,
    criar_renda,
)

URL = f"{API}/amigos/"


def tornar_amigos(ana, bia, email_bia="bia@exemplo.com"):
    ana.post(f"{URL}convites/", {"email": email_bia}, format="json")
    convite = bia.get(URL).data["convites_recebidos"][0]["id"]
    bia.post(f"{URL}convites/{convite}/aceitar/")
    return ana.get(URL).data["amigos"][0]["id"], bia.get(URL).data["amigos"][0]["id"]


class TesteConvites(TestCase):
    def setUp(self):
        self.ana = cliente_autenticado("ana@exemplo.com", nome="Ana")

    def test_resposta_igual_com_ou_sem_conta(self):
        sem_conta = self.ana.post(
            f"{URL}convites/", {"email": "ninguem@exemplo.com"}, format="json"
        )
        cliente_autenticado("bia@exemplo.com", nome="Bia")
        com_conta = self.ana.post(
            f"{URL}convites/", {"email": "bia@exemplo.com"}, format="json"
        )
        self.assertEqual(sem_conta.status_code, 200)
        self.assertEqual(sem_conta.data["mensagem"], com_conta.data["mensagem"])

    def test_quem_cria_conta_depois_ve_o_convite(self):
        self.ana.post(f"{URL}convites/", {"email": "caio@exemplo.com"}, format="json")
        caio = cliente_autenticado("caio@exemplo.com", nome="Caio")
        recebidos = caio.get(URL).data["convites_recebidos"]
        self.assertEqual(recebidos[0]["nome"], "Ana")

    def test_aceitar_cancelar_e_remover(self):
        bia = cliente_autenticado("bia@exemplo.com", nome="Bia")
        id_ana, _ = tornar_amigos(self.ana, bia)
        self.assertEqual(self.ana.get(URL).data["amigos"][0]["nome"], "Bia")
        self.assertEqual(self.ana.post(f"{URL}{id_ana}/remover/").status_code, 200)
        self.assertEqual(self.ana.get(URL).data["amigos"], [])

    def test_nao_convida_a_si_mesmo(self):
        resposta = self.ana.post(
            f"{URL}convites/", {"email": "ana@exemplo.com"}, format="json"
        )
        self.assertEqual(resposta.status_code, 400)


class TesteCompartilhada(TestCase):
    def setUp(self):
        self.ana = cliente_autenticado("ana@exemplo.com", nome="Ana")
        self.bia = cliente_autenticado("bia@exemplo.com", nome="Bia")
        self.amiga, self.da_bia = tornar_amigos(self.ana, self.bia)
        self.mes = formatar_mes(mes_atual())
        self.categoria = criar_categoria(self.ana, "Casa")
        self.categoria_bia = criar_categoria(self.bia, "Casa")

    def _lancar(self, valor="100.01", divisao="igual", **campos):
        return criar_despesa(
            self.ana,
            self.categoria,
            valor=valor,
            data=f"{self.mes}-01",
            compartilhamento={"divisao": divisao, "amigos": [str(self.amiga)]},
            **campos,
        )

    def _total(self, cliente):
        resumo = cliente.get(f"{API}/resumo-mes/", {"mes": self.mes}).data
        return Decimal(resumo["total_despesas"])

    def _reconhecer(self):
        pedido = self.bia.get(f"{API}/compartilhadas/recebidas/").data["pedidos"][0]
        self.assertEqual(pedido["categoria_sugerida"]["nome"], "Casa")
        return self.bia.post(
            f"{API}/compartilhadas/{pedido['id']}/reconhecer/",
            {"categoria": str(self.categoria_bia)},
            format="json",
        )

    def test_meio_a_meio_centavo_fica_com_quem_lancou(self):
        criada = self._lancar()
        self.assertEqual(criada.status_code, 201)
        partes = criada.data["compartilhamento"]
        self.assertEqual(Decimal(partes["sua_parte"]), Decimal("50.01"))
        self.assertEqual(
            Decimal(partes["participantes"][0]["valor_parte"]), Decimal("50.00")
        )

    def test_conta_inteira_ate_reconhecer_depois_so_a_parte(self):
        self._lancar(valor="100.00")
        self.assertEqual(self._total(self.ana), Decimal("100.00"))
        self.assertEqual(self._total(self.bia), Decimal("0.00"))
        self.assertEqual(self._reconhecer().status_code, 200)
        self.assertEqual(self._total(self.ana), Decimal("50.00"))
        self.assertEqual(self._total(self.bia), Decimal("50.00"))
        lista = self.bia.get(f"{API}/despesas/", {"mes": self.mes}).data["despesas"]
        self.assertTrue(lista[0]["de_amigo"])
        self.assertEqual(lista[0]["compartilhamento"]["lancado_por"], "Ana")
        saldo = self.ana.get(URL).data["amigos"][0]
        self.assertEqual(Decimal(saldo["te_deve"]), Decimal("50.00"))

    def test_editar_valor_volta_a_aguardar(self):
        id_ = self._lancar(valor="100.00").data["id"]
        self._reconhecer()
        self.ana.patch(f"{API}/despesas/{id_}/", {"valor": "80.00"}, format="json")
        self.assertEqual(self._total(self.ana), Decimal("80.00"))
        pedidos = self.bia.get(f"{API}/compartilhadas/recebidas/").data["pedidos"]
        self.assertEqual(Decimal(pedidos[0]["sua_parte"]), Decimal("40.00"))

    def test_acerto_abate_e_nao_passa_do_devido(self):
        self._lancar(valor="100.00")
        self._reconhecer()
        acima = self.ana.post(
            f"{URL}{self.amiga}/acertos/", {"valor": "60.00"}, format="json"
        )
        self.assertEqual(acima.status_code, 400)
        feito = self.ana.post(
            f"{URL}{self.amiga}/acertos/", {"valor": "50.00"}, format="json"
        )
        self.assertEqual(Decimal(feito.data["te_deve"]), Decimal("0.00"))
        lista = self.bia.get(f"{API}/despesas/", {"mes": self.mes}).data["despesas"]
        self.assertEqual(lista[0]["situacao"], "paga")
        self.assertEqual(self._total(self.ana), Decimal("50.00"))

    def test_nao_reconhecer_volta_inteira(self):
        self._lancar(valor="100.00")
        pedido = self.bia.get(f"{API}/compartilhadas/recebidas/").data["pedidos"][0]
        self.bia.post(f"{API}/compartilhadas/{pedido['id']}/nao-reconhecer/")
        self.assertEqual(self._total(self.ana), Decimal("100.00"))
        self.assertEqual(
            self.bia.get(f"{API}/compartilhadas/recebidas/").data["pedidos"], []
        )

    def test_remover_amizade_cancela_o_que_aguardava(self):
        self._lancar(valor="100.00")
        self.ana.post(f"{URL}{self.amiga}/remover/")
        self.assertEqual(
            self.bia.get(f"{API}/compartilhadas/recebidas/").data["pedidos"], []
        )
        self.assertEqual(self._total(self.ana), Decimal("100.00"))

    def test_compra_do_amigo_so_no_cartao(self):
        recusada = self._lancar(divisao="amigo")
        self.assertEqual(recusada.status_code, 400)
        cartao = criar_cartao(self.ana).data["id"]
        criada = self._lancar(
            valor="90.00", divisao="amigo", forma_pagamento="cartao", cartao=cartao
        )
        self.assertEqual(criada.status_code, 201)
        self.assertEqual(Decimal(criada.data["compartilhamento"]["sua_parte"]), 0)

    def test_divisao_por_renda_mostra_percentual_e_exige_renda(self):
        corpo = {
            "valor": "100.00",
            "data": f"{self.mes}-01",
            "divisao": "renda",
            "amigos": [str(self.amiga)],
        }
        sem_renda = self.ana.post(
            f"{API}/despesas/simular-divisao/", corpo, format="json"
        )
        self.assertEqual(sem_renda.status_code, 400)
        criar_renda(self.ana, valor="3000.00", tipo="extra", mes_referencia=self.mes)
        criar_renda(self.bia, valor="1000.00", tipo="extra", mes_referencia=self.mes)
        simulada = self.ana.post(
            f"{API}/despesas/simular-divisao/", corpo, format="json"
        ).data
        self.assertEqual(Decimal(simulada["partes"][0]["percentual"]), Decimal("25.00"))
        self.assertEqual(Decimal(simulada["sua_parte"]), Decimal("75.00"))

    def test_so_amigos_aceitos(self):
        caio = cliente_autenticado("caio@exemplo.com", nome="Caio")
        resposta = criar_despesa(
            caio,
            criar_categoria(caio),
            compartilhamento={"divisao": "igual", "amigos": [str(self.amiga)]},
        )
        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(caio.get(f"{URL}{self.amiga}/despesas/").status_code, 404)
