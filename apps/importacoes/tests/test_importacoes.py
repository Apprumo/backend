from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from apps.financeiro.models import Categoria
from apps.financeiro.tests.apoio import (
    API,
    cliente_autenticado,
    criar_cartao,
    criar_categoria,
    criar_despesa,
)
from apps.importacoes.tests.planilha import fazer_xlsx

URL = f"{API}/importacoes/"

OFX = b"""OFXHEADER:100
<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS><BANKTRANLIST>
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20990510<TRNAMT>-45.90<MEMO>Padaria Pao Bom
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20990512<TRNAMT>-120.00<MEMO>Conta de luz
<STMTTRN><TRNTYPE>CREDIT<DTPOSTED>20990515<TRNAMT>1500.00<MEMO>Pix recebido
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20990620<TRNAMT>-10.00<MEMO>Fora do periodo
</BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>
"""


class TesteImportacao(TestCase):
    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")
        self.categoria = criar_categoria(self.cliente, "Casa")
        self.conta = self.cliente.post(
            f"{API}/contas-bancarias/",
            {"banco": "itau", "tipo": "corrente", "apelido": "Itaú"},
            format="json",
        ).data["id"]

    def _enviar(self, conteudo=OFX, nome="extrato.ofx", **campos):
        corpo = {
            "tipo": "conta",
            "conta": self.conta,
            "periodo_inicio": "2099-05-01",
            "periodo_fim": "2099-05-31",
            "arquivo": SimpleUploadedFile(nome, conteudo),
            **campos,
        }
        corpo = {chave: valor for chave, valor in corpo.items() if valor is not None}
        return self.cliente.post(URL, corpo, format="multipart")

    def test_le_classifica_e_vem_tudo_marcado(self):
        criar_despesa(
            self.cliente,
            self.categoria,
            descricao="Luz",
            valor="120.00",
            forma_pagamento="conta_a_pagar",
            data="2099-05-12",
        )
        resposta = self._enviar()
        self.assertEqual(resposta.status_code, 201)
        linhas = resposta.data["linhas"]
        self.assertEqual(len(linhas), 4)
        self.assertEqual(linhas[0]["vira"], "despesa")
        self.assertTrue(linhas[0]["selecionada"])
        self.assertEqual(linhas[1]["vira"], "concilia_despesa")
        self.assertEqual(linhas[2]["vira"], "renda")
        self.assertEqual(linhas[3]["situacao"], "fora")
        self.assertFalse(linhas[3]["selecionada"])
        self.assertEqual(Decimal(resposta.data["totais"]["entradas"]), Decimal("1500"))

    def test_corrige_e_confirma(self):
        importacao = self._enviar().data
        id_ = importacao["id"]
        sem_categoria = self.cliente.post(f"{URL}{id_}/confirmar/")
        self.assertEqual(sem_categoria.status_code, 400)
        self.assertIn("0", sem_categoria.data["erros"]["linhas"])
        corrigida = self.cliente.patch(
            f"{URL}{id_}/linhas/0/",
            {"categoria": str(self.categoria), "descricao": "Padaria"},
            format="json",
        )
        self.assertEqual(corrigida.data["linhas"][0]["descricao"], "Padaria")
        self.cliente.patch(
            f"{URL}{id_}/linhas/1/",
            {"vira": "despesa", "categoria": str(self.categoria)},
            format="json",
        )
        confirmada = self.cliente.post(f"{URL}{id_}/confirmar/")
        self.assertEqual(confirmada.status_code, 200)
        self.assertEqual(confirmada.data["quantidade"], 3)
        resumo = self.cliente.get(f"{API}/resumo-mes/", {"mes": "2099-05"}).data
        self.assertEqual(Decimal(resumo["total_rendas"]), Decimal("1500.00"))
        self.assertEqual(Decimal(resumo["total_despesas"]), Decimal("165.90"))
        historico = self.cliente.get(URL).data["importacoes"]
        self.assertEqual(historico[0]["quantidade"], 3)
        # Mesmo arquivo de novo: o que já entrou não volta marcado.
        de_novo = self._enviar().data["linhas"]
        self.assertEqual(de_novo[1]["situacao"], "ja_lancado")
        self.assertFalse(de_novo[1]["selecionada"])

    def test_desmarcar_todos(self):
        id_ = self._enviar().data["id"]
        resposta = self.cliente.post(
            f"{URL}{id_}/marcar/", {"selecionada": False}, format="json"
        )
        self.assertEqual(resposta.data["totais"]["selecionados"], 0)

    def test_csv_e_fatura_do_cartao(self):
        cartao = criar_cartao(self.cliente).data["id"]
        csv = (
            "Data;Descrição;Valor\n"
            "02/05/2099;Mercado X;250,00\n"
            "03/05/2099;Estorno Loja;-30,00\n"
        ).encode()
        resposta = self._enviar(
            conteudo=csv, nome="fatura.csv", tipo="fatura", conta=None, cartao=cartao
        )
        self.assertEqual(resposta.status_code, 201)
        linhas = resposta.data["linhas"]
        self.assertEqual(linhas[0]["vira"], "compra")
        self.assertEqual(linhas[1]["vira"], "estorno")

    def test_pdf_e_recusado_com_dica(self):
        resposta = self._enviar(conteudo=b"%PDF-1.4", nome="extrato.pdf")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("OFX", resposta.data["mensagem"])

    def test_conta_de_outro_usuario(self):
        outro = cliente_autenticado("bia@exemplo.com")
        resposta = outro.post(
            URL,
            {
                "tipo": "conta",
                "conta": self.conta,
                "periodo_inicio": "2099-05-01",
                "periodo_fim": "2099-05-31",
                "arquivo": SimpleUploadedFile("x.ofx", OFX),
            },
            format="multipart",
        )
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("conta", resposta.data["erros"])


class TestePlanilha(TestCase):
    """Controle antigo em .xlsx: várias abas, categoria e tipo nas colunas."""

    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")
        self.casa = criar_categoria(self.cliente, "Casa")
        conteudo = fazer_xlsx(
            {
                "Jan 2099": [
                    ["Meu controle"],
                    ["Data", "Descrição", "Categoria", "Tipo", "Valor"],
                    ["10/01/2099", "Aluguel", "casa", "Despesa", 1500],
                    ["10/01/2099", "Padaria", "Padaria e café", "Despesa", 30.5],
                    ["05/01/2099", "Salário", "", "Receita", "5.000,00"],
                    ["", "Total", "", "", 6530.5],
                ],
                "Fev 2099": [
                    ["Dia", "Item", "Valor", "Forma"],
                    ["2099-02-03", "Feira", 120, "VR"],
                ],
            }
        )
        self.resposta = self.cliente.post(
            URL,
            {
                "tipo": "planilha",
                "arquivo": SimpleUploadedFile("controle.xlsx", conteudo),
            },
            format="multipart",
        )

    def test_le_todas_as_abas_e_classifica(self):
        self.assertEqual(self.resposta.status_code, 201)
        dados = self.resposta.data
        self.assertEqual(dados["periodo_inicio"], "2099-01-05")
        self.assertEqual(dados["periodo_fim"], "2099-02-03")
        vira = {linha["descricao"]: linha for linha in dados["linhas"]}
        self.assertEqual(vira["Salário"]["vira"], "renda")
        self.assertEqual(vira["Aluguel"]["categoria"], str(self.casa))
        self.assertEqual(vira["Padaria"]["categoria_nome"], "Padaria e café")
        self.assertEqual(vira["Feira"]["vira"], "despesa_vale")
        self.assertNotIn("Total", vira)

    def test_confirma_criando_a_categoria_nova(self):
        id_ = self.resposta.data["id"]
        confirmada = self.cliente.post(f"{URL}{id_}/confirmar/")
        self.assertEqual(confirmada.status_code, 200)
        self.assertEqual(confirmada.data["quantidade"], 4)
        self.assertTrue(Categoria.objects.filter(nome="Padaria e café").exists())
        janeiro = self.cliente.get(f"{API}/resumo-mes/", {"mes": "2099-01"}).data
        self.assertEqual(Decimal(janeiro["total_rendas"]), Decimal("5000.00"))
        self.assertEqual(Decimal(janeiro["total_despesas"]), Decimal("1530.50"))
        fevereiro = self.cliente.get(f"{API}/resumo-mes/", {"mes": "2099-02"}).data
        self.assertEqual(Decimal(fevereiro["vale"]["despesas"]), Decimal("120.00"))
        self.assertEqual(Decimal(fevereiro["total_despesas"]), Decimal("0.00"))

    def test_corrigir_troca_o_que_a_linha_vira(self):
        id_ = self.resposta.data["id"]
        linha = next(
            item
            for item in self.resposta.data["linhas"]
            if item["descricao"] == "Feira"
        )
        corrigida = self.cliente.patch(
            f"{URL}{id_}/linhas/{linha['indice']}/",
            {"vira": "despesa", "categoria": str(self.casa)},
            format="json",
        )
        self.assertEqual(corrigida.status_code, 200)
        self.assertEqual(corrigida.data["linhas"][linha["indice"]]["vira"], "despesa")
