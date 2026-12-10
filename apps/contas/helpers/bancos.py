"""Bancos e formatos de extrato (§13.2).

OFX e CSV valem para qualquer banco. PDF só fica marcado quando um extrato real
daquele banco e tipo for testado; por enquanto nenhum foi, então a tela recomenda
OFX ou CSV.
"""

BANCOS = [
    ("nubank", "Nubank"),
    ("itau", "Itaú"),
    ("bradesco", "Bradesco"),
    ("banco_do_brasil", "Banco do Brasil"),
    ("caixa", "Caixa"),
    ("santander", "Santander"),
    ("inter", "Inter"),
    ("c6", "C6 Bank"),
    ("outro", "Outro banco"),
]

# (banco, tipo de extrato) com PDF testado. Tipos: "conta", "fatura".
PDF_TESTADO = set()


def formatos(banco):
    return {
        "ofx": True,
        "csv": True,
        "pdf_conta": (banco, "conta") in PDF_TESTADO,
        "pdf_fatura": (banco, "fatura") in PDF_TESTADO,
    }


def lista_de_bancos():
    return [
        {"id": id_, "nome": nome, "formatos": formatos(id_)} for id_, nome in BANCOS
    ]


NOME_DO_BANCO = dict(BANCOS)
