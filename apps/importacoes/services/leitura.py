"""Leitura de OFX e CSV (§13.2). Devolve `[{data, descricao, valor}]`, valor com sinal.

O arquivo não é guardado: é lido em memória e descartado.
"""

import csv
import io
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

LIMITE_BYTES = 10 * 1024 * 1024
FORMATOS = {"ofx": "ofx", "qfx": "ofx", "csv": "csv", "txt": "csv", "pdf": "pdf"}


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
    "data": ("data", "date", "dt"),
    "descricao": ("descri", "histor", "lançamento", "lancamento", "title", "estabelec"),
    "valor": ("valor", "amount", "quantia"),
}


def _indice(cabecalho, chaves):
    for i, nome in enumerate(cabecalho):
        if any(chave in nome.lower() for chave in chaves):
            return i
    return None


def ler_csv(texto):
    try:
        dialeto = csv.Sniffer().sniff(texto[:4096], delimiters=";,\t")
    except csv.Error:
        separador = ";" if texto.count(";") > texto.count(",") else ","
        dialeto = type("Dialeto", (csv.excel,), {"delimiter": separador})
    leitor = [linha for linha in csv.reader(io.StringIO(texto), dialeto) if any(linha)]
    if not leitor:
        return []
    cabecalho = leitor[0]
    indices = {campo: _indice(cabecalho, chaves) for campo, chaves in COLUNAS.items()}
    if None in indices.values():
        indices = {"data": 0, "descricao": 1, "valor": 2}
    else:
        leitor = leitor[1:]
    linhas = []
    for linha in leitor:
        try:
            linhas.append(
                {
                    "data": ler_data(linha[indices["data"]]),
                    "descricao": " ".join(linha[indices["descricao"]].split())
                    or "Sem descrição",
                    "valor": ler_valor(linha[indices["valor"]]),
                }
            )
        except (ErroLeitura, IndexError):
            continue  # cabeçalho repetido, total ou linha em branco
    return linhas


def ler_arquivo(arquivo):
    if arquivo.size > LIMITE_BYTES:
        raise ErroLeitura("O arquivo passa de 10 MB.")
    formato = formato_do(arquivo.name)
    if formato is None:
        raise ErroLeitura("Envie um arquivo OFX ou CSV.")
    if formato == "pdf":
        raise ErroLeitura(
            "Leitura de PDF ainda não foi testada para este banco. "
            "Exporte o extrato em OFX ou CSV no app do banco."
        )
    texto = _texto(arquivo.read())
    linhas = ler_ofx(texto) if formato == "ofx" else ler_csv(texto)
    if not linhas:
        raise ErroLeitura("Nenhum lançamento encontrado no arquivo.")
    return formato, linhas
