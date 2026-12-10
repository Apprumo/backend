"""Leitura de OFX, CSV e planilha do Excel .xlsx (§13.2).

Devolve `[{data, descricao, valor, categoria, tipo, forma}]`, valor com sinal; as três
últimas só vêm de colunas da planilha (ou do CSV) quando existem.

O arquivo não é guardado: é lido em memória e descartado.
"""

import csv
import io
import re
import zipfile
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from xml.etree import ElementTree

LIMITE_BYTES = 10 * 1024 * 1024
FORMATOS = {
    "ofx": "ofx",
    "qfx": "ofx",
    "csv": "csv",
    "txt": "csv",
    "xlsx": "xlsx",
    "pdf": "pdf",
}
# Datas do Excel são dias contados a partir de 30/12/1899.
INICIO_EXCEL = date(1899, 12, 30)


class ErroLeitura(Exception):
    pass


def formato_do(nome):
    extensao = nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    return FORMATOS.get(extensao)


def _texto(conteudo):
    for codificacao in ("utf-8-sig", "latin-1"):
        try:
            return conteudo.decode(codificacao)
        except UnicodeDecodeError:
            continue
    raise ErroLeitura("Não foi possível ler o arquivo.")


def ler_valor(texto):
    limpo = re.sub(r"[^\d,.\-+]", "", texto.strip())
    if not limpo:
        raise ErroLeitura("Valor vazio.")
    if "," in limpo and "." in limpo:
        if limpo.rfind(",") > limpo.rfind("."):
            limpo = limpo.replace(".", "").replace(",", ".")
        else:
            limpo = limpo.replace(",", "")
    elif "," in limpo:
        limpo = limpo.replace(",", ".")
    try:
        return Decimal(limpo).quantize(Decimal("0.01"))
    except InvalidOperation as erro:
        raise ErroLeitura(f"Valor inválido: {texto}.") from erro


def ler_data(texto):
    texto = texto.strip()
    if re.fullmatch(r"\d{5}(\.\d+)?", texto):
        return INICIO_EXCEL + timedelta(days=int(float(texto)))
    for formato in ("%d/%m/%Y", "%Y-%m-%d", "%d/%m/%y", "%d-%m-%Y", "%Y%m%d"):
        tamanho = len(date(2000, 12, 31).strftime(formato))
        try:
            return datetime.strptime(texto[:tamanho], formato).date()
        except ValueError:
            continue
    raise ErroLeitura(f"Data inválida: {texto}.")


def _tag(bloco, nome):
    achado = re.search(rf"<{nome}>([^<\r\n]*)", bloco, re.IGNORECASE)
    return achado.group(1).strip() if achado else ""


def ler_ofx(texto):
    linhas = []
    for bloco in re.findall(
        r"<STMTTRN>(.*?)(?:</STMTTRN>|(?=<STMTTRN>)|</BANKTRANLIST>)",
        texto,
        re.IGNORECASE | re.DOTALL,
    ):
        data = _tag(bloco, "DTPOSTED")[:8]
        valor = _tag(bloco, "TRNAMT")
        descricao = _tag(bloco, "MEMO") or _tag(bloco, "NAME")
        if not data or not valor:
            continue
        linhas.append(
            {
                "data": datetime.strptime(data, "%Y%m%d").date(),
                "descricao": " ".join(descricao.split()) or "Sem descrição",
                "valor": ler_valor(valor),
            }
        )
    return linhas


COLUNAS = {
    "data": ("data", "date", "dt", "dia"),
    "descricao": (
        "descri",
        "histor",
        "lançamento",
        "lancamento",
        "title",
        "estabelec",
        "item",
        "nome",
    ),
    "valor": ("valor", "amount", "quantia", "total", "r$"),
}
OPCIONAIS = {
    "categoria": ("categ",),
    "tipo": ("tipo", "entrada", "natureza", "movimento"),
    "forma": ("forma", "pagamento", "meio", "conta", "cartão", "cartao"),
}
LINHAS_PARA_ACHAR_CABECALHO = 15


def _indice(cabecalho, chaves, usados=()):
    for i, nome in enumerate(cabecalho):
        if i in usados:
            continue
        if any(chave in nome.lower() for chave in chaves):
            return i
    return None


def _achar_cabecalho(linhas):
    """Primeira linha (entre as do topo) com colunas de data, descrição e valor."""
    for posicao, cabecalho in enumerate(linhas[:LINHAS_PARA_ACHAR_CABECALHO]):
        indices = {}
        for campo, chaves in COLUNAS.items():
            indices[campo] = _indice(cabecalho, chaves, indices.values())
        if None not in indices.values():
            for campo, chaves in OPCIONAIS.items():
                indices[campo] = _indice(cabecalho, chaves, indices.values())
            return posicao, indices
    return None, None


def _celula(linha, indice):
    if indice is None or indice >= len(linha):
        return ""
    return " ".join(str(linha[indice]).split())


def ler_tabela(linhas, exigir_cabecalho=False):
    """Linhas de células (CSV ou uma aba da planilha) → lançamentos."""
    linhas = [linha for linha in linhas if any(str(c).strip() for c in linha)]
    if not linhas:
        return []
    posicao, indices = _achar_cabecalho(linhas)
    if indices is None:
        if exigir_cabecalho:
            return []
        indices = {"data": 0, "descricao": 1, "valor": 2}
        corpo = linhas
    else:
        corpo = linhas[posicao + 1 :]
    lancamentos = []
    for linha in corpo:
        try:
            lancamento = {
                "data": ler_data(_celula(linha, indices["data"])),
                "descricao": _celula(linha, indices["descricao"]) or "Sem descrição",
                "valor": ler_valor(_celula(linha, indices["valor"])),
            }
        except (ErroLeitura, IndexError, ValueError):
            continue  # cabeçalho repetido, total ou linha em branco
        for campo in OPCIONAIS:
            texto = _celula(linha, indices.get(campo))
            if texto:
                lancamento[campo] = texto[:80]
        lancamentos.append(lancamento)
    return lancamentos


def ler_csv(texto):
    try:
        dialeto = csv.Sniffer().sniff(texto[:4096], delimiters=";,\t")
    except csv.Error:
        separador = ";" if texto.count(";") > texto.count(",") else ","
        dialeto = type("Dialeto", (csv.excel,), {"delimiter": separador})
    return ler_tabela(list(csv.reader(io.StringIO(texto), dialeto)))


# ---- Planilha do Excel (.xlsx): um zip com XML; lida sem biblioteca extra ----

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
NS_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def _coluna(referencia):
    letras = re.match(r"[A-Z]+", referencia or "A").group(0)
    numero = 0
    for letra in letras:
        numero = numero * 26 + ord(letra) - 64
    return numero - 1


def _textos_compartilhados(arquivo_zip):
    try:
        raiz = ElementTree.fromstring(arquivo_zip.read("xl/sharedStrings.xml"))
    except KeyError:
        return []
    return [
        "".join(t.text or "" for t in item.iter(f"{{{NS['m']}}}t"))
        for item in raiz.findall("m:si", NS)
    ]


def _abas(arquivo_zip):
    """Caminhos das abas, na ordem da planilha."""
    livro = ElementTree.fromstring(arquivo_zip.read("xl/workbook.xml"))
    relacoes = ElementTree.fromstring(arquivo_zip.read("xl/_rels/workbook.xml.rels"))
    alvos = {r.get("Id"): r.get("Target") for r in relacoes}
    caminhos = []
    for aba in livro.iter(f"{{{NS['m']}}}sheet"):
        alvo = alvos.get(aba.get(NS_REL), "")
        alvo = alvo.lstrip("/")
        caminhos.append(alvo if alvo.startswith("xl/") else f"xl/{alvo}")
    return caminhos


def _linhas_da_aba(arquivo_zip, caminho, textos):
    raiz = ElementTree.fromstring(arquivo_zip.read(caminho))
    linhas = []
    for linha in raiz.iter(f"{{{NS['m']}}}row"):
        celulas = {}
        for celula in linha.findall("m:c", NS):
            tipo = celula.get("t")
            valor = celula.find("m:v", NS)
            texto = valor.text if valor is not None and valor.text else ""
            if tipo == "s" and texto:
                texto = textos[int(texto)]
            elif tipo == "inlineStr":
                texto = "".join(t.text or "" for t in celula.iter(f"{{{NS['m']}}}t"))
            celulas[_coluna(celula.get("r"))] = texto
        if celulas:
            linhas.append([celulas.get(i, "") for i in range(max(celulas) + 1)])
    return linhas


def ler_xlsx(conteudo):
    """Todas as abas: em cada uma, acha o cabeçalho e lê as linhas."""
    try:
        with zipfile.ZipFile(io.BytesIO(conteudo)) as arquivo_zip:
            textos = _textos_compartilhados(arquivo_zip)
            lancamentos = []
            for caminho in _abas(arquivo_zip):
                linhas = _linhas_da_aba(arquivo_zip, caminho, textos)
                lancamentos.extend(ler_tabela(linhas, exigir_cabecalho=True))
            return lancamentos
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError) as erro:
        raise ErroLeitura(
            "Não foi possível ler a planilha. Salve como .xlsx no Excel."
        ) from erro


def ler_arquivo(arquivo):
    if arquivo.size > LIMITE_BYTES:
        raise ErroLeitura("O arquivo passa de 10 MB.")
    formato = formato_do(arquivo.name)
    if formato is None:
        raise ErroLeitura("Envie um arquivo OFX, CSV ou planilha .xlsx.")
    if formato == "pdf":
        raise ErroLeitura(
            "Leitura de PDF ainda não foi testada para este banco. "
            "Exporte o extrato em OFX ou CSV no app do banco."
        )
    conteudo = arquivo.read()
    if formato == "xlsx":
        linhas = ler_xlsx(conteudo)
    else:
        texto = _texto(conteudo)
        linhas = ler_ofx(texto) if formato == "ofx" else ler_csv(texto)
    if not linhas:
        raise ErroLeitura("Nenhum lançamento encontrado no arquivo.")
    return formato, linhas
