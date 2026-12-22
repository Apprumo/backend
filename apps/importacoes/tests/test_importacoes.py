import json
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from apps.financeiro.models import Categoria, Despesa
from apps.financeiro.tests.apoio import (
    API,
    cliente_autenticado,
    criar_cartao,
    criar_categoria,
    criar_despesa,
    criar_renda,
)
from apps.importacoes.models import ModeloPlanilha
from apps.importacoes.tests.planilha import fazer_xlsx
from apps.parcelamentos.models import Parcela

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
        # A linha "Fora do periodo" nem aparece: fora do período informado nunca vira nada.
        self.assertEqual(len(linhas), 3)
        self.assertEqual(linhas[0]["vira"], "despesa")
        self.assertTrue(linhas[0]["selecionada"])
        self.assertEqual(linhas[1]["vira"], "concilia_despesa")
        self.assertEqual(linhas[2]["vira"], "renda")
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

    def test_pix_recebido_ganha_nome_curto(self):
        # Linha 2 do fixture OFX: "Pix recebido" (sem contraparte identificável).
        linhas = self._enviar().data["linhas"]
        self.assertEqual(linhas[2]["vira"], "renda")
        self.assertEqual(linhas[2]["nome"], "Pix recebido")

    def test_pix_enviado_sugere_categoria_pix(self):
        ofx = (
            b"OFXHEADER:100\n<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS><BANKTRANLIST>\n"
            b"<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20990510<TRNAMT>-80.00"
            b"<MEMO>Transferencia enviada pelo Pix - Loja XYZ - CPF\n"
            b"</BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>\n"
        )
        linhas = self._enviar(conteudo=ofx).data["linhas"]
        self.assertEqual(linhas[0]["vira"], "despesa")
        self.assertEqual(linhas[0]["categoria_nome"], "Pix")
        self.assertEqual(linhas[0]["nome"], "Pix enviado — Loja XYZ")
        # Com a categoria "Pix" já cadastrada, vem sugerida em vez de "categoria_nome".
        pix = criar_categoria(self.cliente, "Pix")
        linhas2 = self._enviar(conteudo=ofx).data["linhas"]
        self.assertEqual(linhas2[0]["categoria"], str(pix))
        self.assertIsNone(linhas2[0]["categoria_nome"])

    def test_pagamento_de_fatura_anterior_vem_desmarcado(self):
        cartao = criar_cartao(self.cliente).data["id"]
        csv = (
            "Data;Descrição;Valor\n"
            "02/05/2099;Pagamento de fatura anterior;500,00\n"
            "03/05/2099;Loja Y 3/12;90,00\n"
        ).encode()
        linhas = self._enviar(
            conteudo=csv, nome="fatura.csv", tipo="fatura", conta=None, cartao=cartao
        ).data["linhas"]
        self.assertEqual(linhas[0]["vira"], "pagamento_fatura")
        self.assertEqual(linhas[0]["situacao"], "paga_fatura")
        self.assertFalse(linhas[0]["selecionada"])
        self.assertEqual(linhas[1]["parcela"], {"numero": 3, "total": 12})

    def test_rdb_vira_aporte_e_resgate_de_objetivo(self):
        # RDB do Nubank é caixinha (objetivo); investimentos vêm de outro banco.
        criar_renda(self.cliente, valor="2000.00", tipo="extra", mes_referencia="2099-05")
        objetivo_id = self.cliente.post(
            f"{API}/objetivos/",
            {"nome": "Viagem", "valor_alvo": "5000.00", "data_alvo": "2099-12"},
            format="json",
        ).data["id"]
        ofx = (
            b"OFXHEADER:100\n<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS><BANKTRANLIST>\n"
            b"<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20990510<TRNAMT>-300.00<MEMO>Aplicacao RDB\n"
            b"<STMTTRN><TRNTYPE>CREDIT<DTPOSTED>20990512<TRNAMT>150.00<MEMO>Resgate RDB\n"
            b"</BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>\n"
        )
        importacao = self._enviar(conteudo=ofx).data
        linhas = importacao["linhas"]
        self.assertEqual(linhas[0]["vira"], "aporte_objetivo")
        self.assertEqual(linhas[0]["objetivo"], objetivo_id)
        self.assertEqual(linhas[1]["vira"], "resgate_objetivo")
        self.assertEqual(linhas[1]["objetivo"], objetivo_id)
        confirmada = self.cliente.post(f"{URL}{importacao['id']}/confirmar/")
        self.assertEqual(confirmada.status_code, 200)
        objetivo = self.cliente.get(f"{API}/objetivos/{objetivo_id}/").data
        self.assertEqual(Decimal(objetivo["guardado"]), Decimal("150.00"))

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
        # A aba "Fev 2099" não tem coluna de categoria ("Dia", "Item", "Valor",
        # "Forma"): a linha "Feira" chega sem categoria nenhuma, e confirmar
        # sem escolher uma é recusado (§13.4, PRECISA_CATEGORIA) — corrige
        # antes de confirmar, como em `test_corrigir_troca_o_que_a_linha_vira`.
        feira = next(
            item for item in self.resposta.data["linhas"] if item["descricao"] == "Feira"
        )
        self.cliente.patch(
            f"{URL}{id_}/linhas/{feira['indice']}/",
            {"categoria": str(self.casa)},
            format="json",
        )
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


class TestePlanilhaComCompraParcelada(TestCase):
    """Bug: planilha com extrato de cartão virava despesa avulsa "no cartão",
    sem parcelamento nem lançar as próximas faturas."""

    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")
        self.casa = criar_categoria(self.cliente, "Casa")
        self.cartao = criar_cartao(self.cliente).data["id"]
        conteudo = fazer_xlsx(
            {
                "Nov 2099": [
                    ["Data", "Descrição", "Valor"],
                    ["03/11/2099", "Amazon Br *Amazon - Parcela 1/4", 97.25],
                ],
            }
        )
        self.resposta = self.cliente.post(
            URL,
            {
                "tipo": "planilha",
                "arquivo": SimpleUploadedFile("cartao.xlsx", conteudo),
            },
            format="multipart",
        )

    def test_linha_vem_com_a_parcela_detectada(self):
        linha = self.resposta.data["linhas"][0]
        self.assertEqual(linha["vira"], "despesa")
        self.assertEqual(linha["parcela"], {"numero": 1, "total": 4})

    def test_corrigir_para_compra_no_cartao_gera_as_parcelas(self):
        id_ = self.resposta.data["id"]
        linha = self.resposta.data["linhas"][0]
        corrigida = self.cliente.patch(
            f"{URL}{id_}/linhas/{linha['indice']}/",
            {
                "vira": "compra",
                "categoria": str(self.casa),
                "cartao": self.cartao,
                "numero_parcelas": 4,
                "valor": "389.00",
            },
            format="json",
        )
        self.assertEqual(corrigida.status_code, 200)
        confirmada = self.cliente.post(f"{URL}{id_}/confirmar/")
        self.assertEqual(confirmada.status_code, 200)
        self.assertEqual(confirmada.data["quantidade"], 1)
        despesa = Despesa.objects.get(usuario__email="ana@exemplo.com")
        self.assertEqual(despesa.forma_pagamento, "parcelado")
        self.assertEqual(str(despesa.cartao_id), self.cartao)
        self.assertEqual(despesa.numero_parcelas, 4)
        parcelas = list(Parcela.objects.filter(despesa=despesa).order_by("numero"))
        self.assertEqual(len(parcelas), 4)
        self.assertEqual(sum(p.valor for p in parcelas), Decimal("389.00"))

    def test_sem_escolher_o_cartao_nao_confirma(self):
        id_ = self.resposta.data["id"]
        linha = self.resposta.data["linhas"][0]
        self.cliente.patch(
            f"{URL}{id_}/linhas/{linha['indice']}/",
            {"vira": "compra", "categoria": str(self.casa)},
            format="json",
        )
        confirmada = self.cliente.post(f"{URL}{id_}/confirmar/")
        self.assertEqual(confirmada.status_code, 400)
        self.assertIn(str(linha["indice"]), confirmada.data["erros"]["linhas"])


class TestePlanilhaPorMes(TestCase):
    """Uma aba por mês, sem coluna de data: blocos "Despesa" e "Ganhos"."""

    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")
        mes = [
            ["Despesa", None, None, None, "Ganhos", None, None, "Saldo", None],
            [None, "Valor", "Parcela", None, None, "Valor", None, None, "Valor"],
            ["Aluguel", 1000, "-", None, "Salário", 3000, None, "Despesa", 1300],
            ["Sofá", 200, "5/10", None, "Total", 3000, None, "Ganho", 3000],
            ["Energia", 0, None, None, None, None, None, None, None],
            ["Spotify", 100, None, None, "Observações", None, None, None, None],
            ["Total", 1300, None, None, None, None, None, None, None],
            ["Casa", 900, None, None, None, None, None, None, None],
            [],
            ["Despesa Rebeca", None, None, None, None, None, None, None, None],
            [None, "Valor", "Parcela", None, None, None, None, None, None],
            ["Mãe", 65, "-", None, None, None, None, None, None],
            ["Total", 65, None, None, None, None, None, None, None],
        ]
        digitado_errado = [["ç", None, None, None, "Ganhos"], *mes[1:4]]
        conteudo = fazer_xlsx(
            {
                "Rascunho": [["Despesa"], ["Qualquer", 10]],
                "Janeiro": mes,
                "Fevereiro": digitado_errado,
                "Fevereiro de novo": mes[:4],
            }
        )
        self.resposta = self.cliente.post(
            URL,
            {
                "tipo": "planilha",
                "arquivo": SimpleUploadedFile("Despesas_2024.xlsx", conteudo),
            },
            format="multipart",
        )

    def test_le_os_blocos_de_cada_mes(self):
        self.assertEqual(self.resposta.status_code, 201)
        linhas = self.resposta.data["linhas"]
        janeiro = {
            linha["descricao"]: linha
            for linha in linhas
            if linha["data"] == "2024-01-01"
        }
        self.assertEqual(
            set(janeiro),
            {
                "Aluguel",
                "Sofá (parcela 5/10)",
                "Spotify",
                "Salário",
                "Mãe · Despesa Rebeca",
            },
        )
        self.assertEqual(janeiro["Aluguel"]["vira"], "despesa")
        self.assertEqual(janeiro["Salário"]["vira"], "renda")
        self.assertTrue(janeiro["Aluguel"]["selecionada"])
        # Bloco de outra pessoa vem desmarcado.
        self.assertFalse(janeiro["Mãe · Despesa Rebeca"]["selecionada"])

    def test_titulo_com_erro_e_aba_repetida(self):
        fevereiro = [
            linha
            for linha in self.resposta.data["linhas"]
            if linha["data"] == "2024-02-01"
        ]
        marcadas = {linha["descricao"] for linha in fevereiro if linha["selecionada"]}
        self.assertEqual(marcadas, {"Aluguel", "Sofá (parcela 5/10)", "Salário"})
        # A segunda aba de fevereiro vem toda desmarcada, com o nome da aba.
        repetidas = [
            linha
            for linha in fevereiro
            if "aba Fevereiro de novo" in linha["descricao"]
        ]
        self.assertEqual(len(repetidas), 3)
        self.assertFalse(any(linha["selecionada"] for linha in repetidas))


def _extrato(nome_aba):
    """Formato que a detecção automática não entende: entrada e saída separadas."""
    return fazer_xlsx(
        {
            nome_aba: [
                ["Minhas contas"],
                [],
                ["Quando", "O quê", "Entrou", "Saiu"],
                ["03/01/2024", "Salário", "4.000,00", ""],
                ["05/01/2024", "Aluguel", "", "1.200,00"],
                ["09/01/2024", "Mercado", "", 350.4],
                ["", "Soma", 4000, 1550.4],
            ]
        }
    )


AJUSTE = {
    "aba_exemplo": "Jan",
    "blocos": [
        {
            "linha_cabecalho": 3,
            "coluna_descricao": "B",
            "tipo": "colunas_separadas",
            "coluna_entrada": "C",
            "coluna_saida": "D",
            "data": "coluna",
            "coluna_data": "A",
            "parar_em": "soma",
        }
    ],
}


class TesteAjustePlanilha(TestCase):
    """Formato livre: a pessoa diz as colunas na prévia e salva como modelo."""

    def setUp(self):
        self.cliente = cliente_autenticado("ana@exemplo.com")

    def _previa(self, conteudo, mapeamento=None):
        corpo = {"arquivo": SimpleUploadedFile("contas.xlsx", conteudo)}
        if mapeamento:
            corpo["mapeamento"] = json.dumps(mapeamento)
        return self.cliente.post(f"{URL}previa-planilha/", corpo, format="multipart")

    def test_previa_mostra_abas_e_nao_reconhece_sozinha(self):
        resposta = self._previa(_extrato("Jan"))
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["usando"], "automatico")
        self.assertEqual(resposta.data["resultado"]["quantidade"], 0)
        aba = resposta.data["abas"][0]
        self.assertEqual(aba["nome"], "Jan")
        self.assertEqual(aba["linhas"][2][:4], ["Quando", "O quê", "Entrou", "Saiu"])

    def test_previa_com_ajuste_conta_os_lancamentos(self):
        resposta = self._previa(_extrato("Jan"), AJUSTE)
        self.assertEqual(resposta.status_code, 200)
        resultado = resposta.data["resultado"]
        self.assertEqual(resultado["quantidade"], 3)
        salario = resultado["exemplos"][0]
        self.assertEqual(salario["descricao"], "Salário")
        self.assertTrue(salario["entrada"])
        self.assertEqual(salario["valor"], "4000.00")
        self.assertFalse(resultado["exemplos"][1]["entrada"])

    def test_ajuste_invalido_diz_a_coluna_que_falta(self):
        ruim = {"blocos": [{**AJUSTE["blocos"][0], "coluna_saida": ""}]}
        resposta = self._previa(_extrato("Jan"), ruim)
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("coluna_saida", str(resposta.data["erros"]))

    def test_importa_salva_modelo_e_usa_no_proximo_arquivo(self):
        resposta = self.cliente.post(
            URL,
            {
                "tipo": "planilha",
                "arquivo": SimpleUploadedFile("contas.xlsx", _extrato("Jan")),
                "mapeamento": json.dumps(AJUSTE),
                "salvar_modelo": "true",
                "nome_modelo": "Minhas contas",
            },
            format="multipart",
        )
        self.assertEqual(resposta.status_code, 201)
        vira = {linha["descricao"]: linha["vira"] for linha in resposta.data["linhas"]}
        self.assertEqual(
            vira, {"Salário": "renda", "Aluguel": "despesa", "Mercado": "despesa"}
        )
        modelo = ModeloPlanilha.objects.get(nome="Minhas contas")
        self.assertEqual(modelo.mapeamento["blocos"][0]["cabecalhos"]["B"], "o que")

        # Arquivo novo, aba com outro nome e o mesmo cabeçalho: usa o modelo.
        previa = self._previa(_extrato("Fevereiro"))
        self.assertEqual(previa.data["usando"], "modelo")
        self.assertEqual(previa.data["modelo"]["nome"], "Minhas contas")
        self.assertEqual(previa.data["resultado"]["quantidade"], 3)

        lista = self.cliente.get(f"{URL}modelos/")
        self.assertEqual(len(lista.data["modelos"]), 1)
        excluido = self.cliente.delete(f"{URL}modelos/{modelo.pk}/")
        self.assertEqual(excluido.status_code, 200)
        self.assertEqual(self._previa(_extrato("Março")).data["usando"], "automatico")

    def test_modelo_de_outra_pessoa_nao_aparece(self):
        outra = cliente_autenticado("bia@exemplo.com")
        outra.post(
            URL,
            {
                "tipo": "planilha",
                "arquivo": SimpleUploadedFile("contas.xlsx", _extrato("Jan")),
                "mapeamento": json.dumps(AJUSTE),
                "salvar_modelo": "true",
                "nome_modelo": "Da Bia",
            },
            format="multipart",
        )
        self.assertEqual(self.cliente.get(f"{URL}modelos/").data["modelos"], [])
        self.assertEqual(self._previa(_extrato("Jan")).data["usando"], "automatico")
