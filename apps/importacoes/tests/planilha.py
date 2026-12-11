"""Monta .xlsx pequenos para os testes da importação de planilha."""

import io
import zipfile
from xml.sax.saxutils import escape

TIPOS = "http://schemas.openxmlformats.org/package/2006/content-types"
PRINCIPAL = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
RELACOES = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACOTE = "http://schemas.openxmlformats.org/package/2006/relationships"


def _coluna(indice):
    letras = ""
    indice += 1
    while indice:
        indice, resto = divmod(indice - 1, 26)
        letras = chr(65 + resto) + letras
    return letras


def _celula(referencia, valor):
    if isinstance(valor, int | float):
        return f'<c r="{referencia}"><v>{valor}</v></c>'
    texto = escape(str(valor))
    return f'<c r="{referencia}" t="inlineStr"><is><t>{texto}</t></is></c>'


def fazer_xlsx(abas):
    """`{nome da aba: [[células]]}` → bytes de um .xlsx mínimo (para os testes)."""
    saida = io.BytesIO()
    with zipfile.ZipFile(saida, "w") as arquivo:
        arquivo.writestr("[Content_Types].xml", f'<Types xmlns="{TIPOS}"/>')
        folhas = "".join(
            f'<sheet name="{escape(nome)}" sheetId="{i + 1}" r:id="rId{i + 1}"/>'
            for i, nome in enumerate(abas)
        )
        arquivo.writestr(
            "xl/workbook.xml",
            f'<workbook xmlns="{PRINCIPAL}" xmlns:r="{RELACOES}">'
            f"<sheets>{folhas}</sheets></workbook>",
        )
        relacoes = "".join(
            f'<Relationship Id="rId{i + 1}" Type="worksheet" '
            f'Target="worksheets/sheet{i + 1}.xml"/>'
            for i in range(len(abas))
        )
        arquivo.writestr(
            "xl/_rels/workbook.xml.rels",
            f'<Relationships xmlns="{PACOTE}">{relacoes}</Relationships>',
        )
        for i, linhas in enumerate(abas.values()):
            corpo = "".join(
                f'<row r="{r}">'
                + "".join(
                    _celula(f"{_coluna(c)}{r}", v)
                    for c, v in enumerate(linha)
                    if v is not None  # célula vazia: não vai para o arquivo
                )
                + "</row>"
                for r, linha in enumerate(linhas, 1)
            )
            arquivo.writestr(
                f"xl/worksheets/sheet{i + 1}.xml",
                f'<worksheet xmlns="{PRINCIPAL}"><sheetData>{corpo}</sheetData>'
                "</worksheet>",
            )
    return saida.getvalue()
