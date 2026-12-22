from apps.amigos.tests.test_amigos import tornar_amigos
from apps.emprestimos.tests.apoio import URL, criar_emprestimo
from apps.financeiro.tests.apoio import cliente_autenticado
from django.test import TestCase


class TesteEmprestimos(TestCase):
    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com", nome="Ana")

    def test_cria_lista_e_calcula_situacao(self):
        criado = criar_emprestimo(self.cliente)
        self.assertEqual(criado.status_code, 201)
        self.assertEqual(criado.data["situacao"], "em_aberto")
        self.assertEqual(criado.data["saldo_pendente"], "300.00")
        self.assertEqual(criado.data["nome_contato"], "Caio")
        listados = self.cliente.get(URL).data["emprestimos"]
        self.assertEqual(len(listados), 1)

    def test_tipo_tomado_tambem_e_aceito(self):
        criado = criar_emprestimo(self.cliente, tipo="tomado")
        self.assertEqual(criado.status_code, 201)
        self.assertEqual(
            self.cliente.get(f"{URL}resumo/").data["a_pagar"][0]["id"],
            criado.data["id"],
        )

    def test_exige_amigo_ou_nome(self):
        resposta = criar_emprestimo(self.cliente, nome_contato="")
        self.assertEqual(resposta.status_code, 400)

    def test_valor_tem_que_ser_maior_que_zero(self):
        resposta = criar_emprestimo(self.cliente, valor_total="0.00")
        self.assertEqual(resposta.status_code, 400)

    def test_amizade_precisa_ser_aceita_e_do_usuario(self):
        bia = cliente_autenticado("bia@exemplo.com", nome="Bia")
        id_ana, _ = tornar_amigos(self.cliente, bia)
        resposta = criar_emprestimo(self.cliente, nome_contato="", amizade=id_ana)
        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.data["nome_contato"], "Bia")

    def test_recusa_amizade_de_outro_usuario(self):
        bia = cliente_autenticado("bia@exemplo.com", nome="Bia")
        caio = cliente_autenticado("caio@exemplo.com", nome="Caio")
        # `tornar_amigos(ana, bia, email_bia=...)`: aqui quem convida é a Bia e
        # quem aceita é o Caio, então o e-mail do convite tem que ser o dele -
        # sem isso, o convite ia (por padrão) para "bia@exemplo.com", ou seja,
        # para ela mesma, e o Caio nunca tinha convite nenhum para aceitar.
        id_bia, _ = tornar_amigos(bia, caio, email_bia="caio@exemplo.com")
        resposta = criar_emprestimo(self.cliente, nome_contato="", amizade=id_bia)
        self.assertEqual(resposta.status_code, 400)

    def test_isolamento(self):
        id_ = criar_emprestimo(self.cliente).data["id"]
        outro = cliente_autenticado("bia@exemplo.com")
        self.assertEqual(outro.get(f"{URL}{id_}/").status_code, 404)
        self.assertEqual(outro.post(f"{URL}{id_}/finalizar/").status_code, 404)
        self.assertEqual(outro.delete(f"{URL}{id_}/").status_code, 404)

    def test_excluir_e_logico(self):
        id_ = criar_emprestimo(self.cliente).data["id"]
        self.assertEqual(self.cliente.delete(f"{URL}{id_}/").status_code, 200)
        self.assertEqual(self.cliente.get(URL).data["emprestimos"], [])

    def test_finalizar_tira_do_resumo_mas_mantem_no_historico(self):
        id_ = criar_emprestimo(self.cliente).data["id"]
        self.assertEqual(len(self.cliente.get(f"{URL}resumo/").data["a_receber"]), 1)
        resposta = self.cliente.post(f"{URL}{id_}/finalizar/")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["situacao"], "finalizado")
        self.assertEqual(self.cliente.get(f"{URL}resumo/").data["a_receber"], [])
        self.assertEqual(len(self.cliente.get(URL).data["emprestimos"]), 1)
