from decimal import Decimal

from django.test import TestCase

from apps.financeiro.models import Despesa
from apps.financeiro.tests.apoio import (
    API,
    cliente_autenticado,
    criar_categoria,
    criar_despesa,
)


class TesteDespesas(TestCase):
    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")
        self.categoria = criar_categoria(self.cliente)

    def _despesas_do_mes(self, mes, cliente=None):
        resposta = (cliente or self.cliente).get(f"{API}/despesas/", {"mes": mes})
        self.assertEqual(resposta.status_code, 200)
        return resposta.data["despesas"]

    def test_despesa_a_vista_nasce_paga(self):
        criada = criar_despesa(self.cliente, self.categoria, valor="12.34")
        self.assertEqual(criada.status_code, 201)
        self.assertIn("mensagem", criada.data)
        despesas = self._despesas_do_mes("2099-05")
        self.assertEqual(len(despesas), 1)
        self.assertEqual(despesas[0]["situacao"], "paga")
        self.assertEqual(Decimal(despesas[0]["valor"]), Decimal("12.34"))
        self.assertEqual(despesas[0]["categoria"]["nome"], "Mercado")

    def test_conta_a_pagar_futura_fica_a_pagar_e_vencida_fica_atrasada(self):
        criar_despesa(self.cliente, self.categoria, forma_pagamento="conta_a_pagar")
        criar_despesa(
            self.cliente,
            self.categoria,
            forma_pagamento="conta_a_pagar",
            data="2001-03-10",
        )
        self.assertEqual(self._despesas_do_mes("2099-05")[0]["situacao"], "a_pagar")
        self.assertEqual(self._despesas_do_mes("2001-03")[0]["situacao"], "atrasada")

    def test_marca_e_desmarca_paga(self):
        id_despesa = criar_despesa(
            self.cliente, self.categoria, forma_pagamento="conta_a_pagar"
        ).data["id"]
        paga = self.cliente.post(f"{API}/despesas/{id_despesa}/pagar/", format="json")
        self.assertEqual(paga.status_code, 200)
        self.assertEqual(paga.data["situacao"], "paga")
        desfeita = self.cliente.post(
            f"{API}/despesas/{id_despesa}/desfazer-pagamento/", format="json"
        )
        self.assertEqual(desfeita.status_code, 200)
        self.assertEqual(desfeita.data["situacao"], "a_pagar")

    def test_despesa_a_vista_nao_tem_pagar(self):
        id_despesa = criar_despesa(self.cliente, self.categoria).data["id"]
        resposta = self.cliente.post(f"{API}/despesas/{id_despesa}/pagar/")
        self.assertEqual(resposta.status_code, 400)
        desfazer = self.cliente.post(f"{API}/despesas/{id_despesa}/desfazer-pagamento/")
        self.assertEqual(desfazer.status_code, 400)

    def test_fixa_vale_nos_meses_seguintes_e_e_paga_por_mes(self):
        id_despesa = criar_despesa(
            self.cliente,
            self.categoria,
            forma_pagamento="conta_a_pagar",
            repeticao="fixa",
            data="2099-01-31",
        ).data["id"]
        self.assertEqual(self._despesas_do_mes("2098-12"), [])
        fevereiro = self._despesas_do_mes("2099-02")
        self.assertEqual(fevereiro[0]["data_no_mes"], "2099-02-28")

        self.cliente.post(
            f"{API}/despesas/{id_despesa}/pagar/", {"mes": "2099-02"}, format="json"
        )
        self.assertEqual(self._despesas_do_mes("2099-02")[0]["situacao"], "paga")
        self.assertEqual(self._despesas_do_mes("2099-03")[0]["situacao"], "a_pagar")

    def test_encerrar_fixa_tira_dos_meses_seguintes(self):
        id_despesa = criar_despesa(
            self.cliente, self.categoria, repeticao="fixa", data="2099-01-05"
        ).data["id"]
        resposta = self.cliente.post(
            f"{API}/despesas/{id_despesa}/encerrar/", {"mes": "2099-03"}, format="json"
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["encerrada_em"], "2099-03")
        self.assertEqual(len(self._despesas_do_mes("2099-03")), 1)
        self.assertEqual(self._despesas_do_mes("2099-04"), [])

    def test_nao_paga_em_mes_em_que_a_despesa_nao_vale(self):
        id_despesa = criar_despesa(
            self.cliente, self.categoria, forma_pagamento="conta_a_pagar"
        ).data["id"]
        resposta = self.cliente.post(
            f"{API}/despesas/{id_despesa}/pagar/", {"mes": "2099-06"}, format="json"
        )
        self.assertEqual(resposta.status_code, 400)

    def test_recusa_valor_zero_e_forma_de_cartao(self):
        zero = criar_despesa(self.cliente, self.categoria, valor="0.00")
        self.assertEqual(zero.status_code, 400)
        self.assertIn("valor", zero.data["erros"])
        cartao = criar_despesa(self.cliente, self.categoria, forma_pagamento="cartao")
        self.assertEqual(cartao.status_code, 400)
        self.assertIn("forma_pagamento", cartao.data["erros"])

    def test_recusa_categoria_de_outro_usuario(self):
        outro = cliente_autenticado("bia@exemplo.com", "Bia")
        categoria_da_bia = criar_categoria(outro, "Da Bia")
        resposta = criar_despesa(self.cliente, categoria_da_bia)
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("categoria", resposta.data["erros"])

    def test_edita_e_exclui_logicamente(self):
        id_despesa = criar_despesa(self.cliente, self.categoria).data["id"]
        editada = self.cliente.patch(
            f"{API}/despesas/{id_despesa}/",
            {"descricao": "Feira", "observacao": "Com a família"},
            format="json",
        )
        self.assertEqual(editada.status_code, 200)
        self.assertEqual(editada.data["descricao"], "Feira")
        self.assertEqual(editada.data["observacao"], "Com a família")

        excluida = self.cliente.delete(f"{API}/despesas/{id_despesa}/")
        self.assertEqual(excluida.status_code, 200)
        self.assertTrue(Despesa.todos.get(pk=id_despesa).excluido)
        self.assertEqual(self._despesas_do_mes("2099-05"), [])

    def test_mes_invalido(self):
        resposta = self.cliente.get(f"{API}/despesas/", {"mes": "2099-13"})
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("mensagem", resposta.data)

    def test_usuario_nao_acessa_despesa_de_outro(self):
        id_despesa = criar_despesa(
            self.cliente, self.categoria, forma_pagamento="conta_a_pagar"
        ).data["id"]
        outro = cliente_autenticado("bia@exemplo.com", "Bia")
        url = f"{API}/despesas/{id_despesa}/"
        self.assertEqual(outro.get(url).status_code, 404)
        self.assertEqual(
            outro.patch(url, {"descricao": "x"}, format="json").status_code, 404
        )
        self.assertEqual(outro.post(f"{url}pagar/").status_code, 404)
        self.assertEqual(outro.delete(url).status_code, 404)
        self.assertEqual(self._despesas_do_mes("2099-05", outro), [])
        self.assertFalse(Despesa.todos.get(pk=id_despesa).excluido)
