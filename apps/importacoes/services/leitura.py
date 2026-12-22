"""Leitura de OFX, CSV e planilha do Excel .xlsx (§13.2).

Devolve `[{data, descricao, valor, categoria, tipo, forma, marcar}]`, valor com sinal;
as quatro últimas só vêm da planilha (ou do CSV) quando existem. `marcar=False` pede
que a linha venha desmarcada na revisão.

Planilha: cada aba é lida como tabela (colunas de data, descrição e valor) ou, sem
elas, como aba de um mês ("Janeiro", "Fev 2026"…) com blocos "Despesa" e "Ganhos".

O arquivo não é guardado: é lido em memória e descartado.
"""

import csv
import io
import re
import unicodedata
import zipfile
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from xml.etree import ElementTree

LIMITE_BYTES = 10 * 1024 * 1024
# Protege contra "zip bomb": .xlsx pequeno que descomprime para muitos GB.
LIMITE_DESCOMPRIMIDO_BYTES = 50 * 1024 * 1024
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


def _ler_entrada_zip(arquivo_zip, caminho):
    """Lê uma entrada do .xlsx (zip) recusando payload que infla demais ao descomprimir."""
    info = arquivo_zip.getinfo(caminho)
    if info.file_size > LIMITE_DESCOMPRIMIDO_BYTES:
        raise ErroLeitura(
            "Não foi possível ler a planilha. Salve como .xlsx no Excel."
        )
    return arquivo_zip.read(caminho)


def _textos_compartilhados(arquivo_zip):
    try:
        raiz = ElementTree.fromstring(_ler_entrada_zip(arquivo_zip, "xl/sharedStrings.xml"))
    except KeyError:
        return []
    return [
        "".join(t.text or "" for t in item.iter(f"{{{NS['m']}}}t"))
        for item in raiz.findall("m:si", NS)
    ]


def _abas(arquivo_zip):
    """(nome, caminho) das abas, na ordem da planilha."""
    livro = ElementTree.fromstring(_ler_entrada_zip(arquivo_zip, "xl/workbook.xml"))
    relacoes = ElementTree.fromstring(
        _ler_entrada_zip(arquivo_zip, "xl/_rels/workbook.xml.rels")
    )
    alvos = {r.get("Id"): r.get("Target") for r in relacoes}
    caminhos = []
    for aba in livro.iter(f"{{{NS['m']}}}sheet"):
        alvo = alvos.get(aba.get(NS_REL), "")
        alvo = alvo.lstrip("/")
        caminho = alvo if alvo.startswith("xl/") else f"xl/{alvo}"
        caminhos.append((aba.get("name") or "", caminho))
    return caminhos


def _linhas_da_aba(arquivo_zip, caminho, textos):
    raiz = ElementTree.fromstring(_ler_entrada_zip(arquivo_zip, caminho))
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
        # Linha vazia não vem no arquivo: completa para o número da linha bater
        # com o do Excel (o ajuste de colunas usa "linha do cabeçalho").
        numero = int(linha.get("r") or len(linhas) + 1)
        while len(linhas) < numero - 1:
            linhas.append([])
        if celulas:
            linhas.append([celulas.get(i, "") for i in range(max(celulas) + 1)])
        else:
            linhas.append([])
    return linhas


# ---- Aba de um mês: blocos "Despesa" e "Ganhos" com nome e valor, sem data ----

MESES = (
    "jan",
    "fev",
    "mar",
    "abr",
    "mai",
    "jun",
    "jul",
    "ago",
    "set",
    "out",
    "nov",
    "dez",
)
NOMES_DOS_MESES = (
    "janeiro",
    "fevereiro",
    "marco",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
)
BLOCOS_SAIDA = ("despesa", "despesas", "gasto", "gastos", "saida", "saidas")
BLOCOS_ENTRADA = ("ganho", "ganhos", "receita", "receitas", "renda", "rendas")
BLOCOS_ENTRADA += ("entrada", "entradas")
PARCELA = re.compile(r"^\d{1,2}/\d{1,2}( e \d{1,2}/\d{1,2})*$")


def _normal(texto):
    sem_acento = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore")
    return " ".join(sem_acento.decode().lower().split())


def mes_da_aba(nome, ano_padrao):
    """'Janeiro' → (ano_padrao, 1); 'Fev 2026' → (2026, 2). Sem mês → None."""
    palavras = re.findall(r"[a-z]+|\d{4}", _normal(nome))
    # Nome inteiro ou abreviado ("Março", "mar"); "Outros" não é outubro.
    mes = next(
        (
            MESES.index(p[:3]) + 1
            for p in palavras
            if p[:3] in MESES and p in (p[:3], NOMES_DOS_MESES[MESES.index(p[:3])])
        ),
        None,
    )
    if mes is None:
        return None
    ano = next(
        (int(p) for p in palavras if p.isdigit() and 2000 <= int(p) <= 2100), None
    )
    return ano or ano_padrao, mes


def _bloco(texto):
    """'Despesa' → ('saida', True); 'Despesa Rebeca' → ('saida', False)."""
    palavras = _normal(texto).split()
    if not palavras:
        return None
    if palavras[0] in BLOCOS_SAIDA:
        return "saida", len(palavras) == 1
    if palavras[0] in BLOCOS_ENTRADA:
        return "entrada", len(palavras) == 1
    return None


def _coluna_com(linhas, linha, coluna, palavra):
    """Coluna, nas 2 linhas abaixo do título do bloco, cujo cabeçalho tem a palavra."""
    for i in (linha, linha + 1, linha + 2):
        if i >= len(linhas):
            break
        for j in range(coluna + 1, min(coluna + 4, len(linhas[i]))):
            if palavra in _normal(linhas[i][j]):
                return i, j
    return None, None


def titulos_da_aba(linhas):
    """[(linha, coluna, título, (tipo, principal))] dos blocos de uma aba de mês."""
    achados = []
    for i, linha in enumerate(linhas):
        titulos = {}
        for c, texto in enumerate(linha):
            bloco = _bloco(texto)
            # Título de bloco: a célula da direita é vazia (no quadro "Saldo",
            # "Despesa" é um rótulo com o total ao lado).
            if bloco is not None and not _celula(linha, c + 1):
                titulos[c] = bloco
        _completar_titulo(linhas, i, titulos)
        achados.extend((i, c, linha[c], bloco) for c, bloco in titulos.items())
    return achados


def ler_aba_mensal(nome, linhas, ano_padrao):
    """Lê os blocos de uma aba de mês. Lançamentos no dia 1 do mês da aba."""
    mes = mes_da_aba(nome, ano_padrao)
    if mes is None:
        return []
    data = date(mes[0], mes[1], 1)
    lancamentos = []
    for i, c, titulo, bloco in titulos_da_aba(linhas):
        lancamentos.extend(_ler_bloco(linhas, i, c, titulo, bloco, data))
    return lancamentos


def _completar_titulo(linhas, i, titulos):
    """Título apagado ou com erro de digitação ("ç" no lugar de "Despesa").

    Se a linha tem só um bloco conhecido e, na primeira coluna, há outro bloco
    com "Valor" logo abaixo, ele é o do tipo que falta.
    """
    tipos = {tipo for tipo, _ in titulos.values()}
    if len(titulos) != 1 or 0 in titulos or i + 1 >= len(linhas):
        return
    if "valor" in _normal(_celula(linhas[i + 1], 1)):
        falta = "entrada" if "saida" in tipos else "saida"
        titulos[0] = (falta, True)


def colunas_do_bloco(linhas, i, c):
    """(linha onde começam os valores, coluna do valor, coluna da parcela)."""
    linha_valor, col_valor = _coluna_com(linhas, i, c, "valor")
    if col_valor is None:
        linha_valor, col_valor = i, c + 1
    _, col_parcela = _coluna_com(linhas, i, c, "parcela")
    return max(i, linha_valor) + 1, col_valor, col_parcela


def _ler_bloco(linhas, i, c, titulo, bloco, data):
    tipo, principal = bloco
    inicio, col_valor, col_parcela = colunas_do_bloco(linhas, i, c)
    lancamentos = []
    for linha in linhas[inicio:]:
        rotulo = _celula(linha, c)
        normal = _normal(rotulo)
        if normal.startswith("total") or _bloco(rotulo):
            break
        try:
            valor = ler_valor(_celula(linha, col_valor))
        except ErroLeitura:
            continue
        if not rotulo or valor == 0:
            continue
        descricao = rotulo
        parcela = _celula(linha, col_parcela)
        if PARCELA.match(parcela):
            descricao = f"{descricao} (parcela {parcela})"
        if not principal:
            descricao = f"{descricao} · {' '.join(titulo.split())}"
        lancamentos.append(
            {
                "data": data,
                "descricao": descricao[:120],
                "valor": abs(valor),
                "tipo": tipo,
                # Bloco de outra pessoa ("Despesa Rebeca") ou valor negativo:
                # vem desmarcado para você decidir.
                "marcar": principal and valor > 0,
            }
        )
    return lancamentos


def _marcar_repetidas_e_futuras(nome, lancamentos, meses_lidos):
    """Segunda aba do mesmo mês e meses ainda por vir (planejamento): desmarcados."""
    if not lancamentos:
        return
    mes = lancamentos[0]["data"]
    repetida = mes in meses_lidos
    meses_lidos.add(mes)
    futura = mes > date.today().replace(day=1)
    for lancamento in lancamentos:
        if repetida:
            lancamento["descricao"] = f"{lancamento['descricao']} · aba {nome}"[:120]
        if repetida or futura:
            lancamento["marcar"] = False


def abas_xlsx(conteudo):
    """[(nome da aba, linhas de células em texto)], na ordem da planilha."""
    try:
        with zipfile.ZipFile(io.BytesIO(conteudo)) as arquivo_zip:
            textos = _textos_compartilhados(arquivo_zip)
            return [
                (nome, _linhas_da_aba(arquivo_zip, caminho, textos))
                for nome, caminho in _abas(arquivo_zip)
            ]
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError) as erro:
        raise ErroLeitura(
            "Não foi possível ler a planilha. Salve como .xlsx no Excel."
        ) from erro


def ler_automatico(abas, ano_padrao=None):
    """Cada aba como tabela (com cabeçalho) ou, sem ele, como aba de um mês."""
    ano_padrao = ano_padrao or date.today().year
    lancamentos = []
    meses_lidos = set()
    for nome, linhas in abas:
        da_aba = ler_tabela(linhas, exigir_cabecalho=True)
        if not da_aba:
            da_aba = ler_aba_mensal(nome, linhas, ano_padrao)
            _marcar_repetidas_e_futuras(nome, da_aba, meses_lidos)
        for lancamento in da_aba:
            lancamento["aba"] = nome
        lancamentos.extend(da_aba)
    return lancamentos


def ler_xlsx(conteudo, ano_padrao=None):
    return ler_automatico(abas_xlsx(conteudo), ano_padrao)


def ano_do_nome(nome_arquivo):
    """Aba "Janeiro" sem ano: usa o ano do nome do arquivo ("Gastos_2025.xlsx")."""
    ano = re.search(r"(?<!\d)(20\d{2})(?!\d)", nome_arquivo or "")
    return int(ano.group(1)) if ano else None


def _validar_arquivo(arquivo):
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
    return formato


def abrir_planilha(arquivo):
    """(formato, abas) de um .xlsx ou CSV, para a prévia e o mapeamento."""
    formato = _validar_arquivo(arquivo)
    if formato == "ofx":
        raise ErroLeitura("OFX já vem organizado: importe como extrato da conta.")
    conteudo = arquivo.read()
    if formato == "xlsx":
        return formato, abas_xlsx(conteudo)
    texto = _texto(conteudo)
    try:
        dialeto = csv.Sniffer().sniff(texto[:4096], delimiters=";,\t")
    except csv.Error:
        separador = ";" if texto.count(";") > texto.count(",") else ","
        dialeto = type("Dialeto", (csv.excel,), {"delimiter": separador})
    return formato, [(arquivo.name, list(csv.reader(io.StringIO(texto), dialeto)))]


NENHUM_LANCAMENTO = (
    "Nenhum lançamento encontrado no arquivo. Na planilha, use colunas de "
    'data, descrição e valor, abas com o nome do mês e blocos "Despesa" e '
    '"Ganhos", ou ajuste as colunas na prévia.'
)


def ler_arquivo(arquivo):
    formato = _validar_arquivo(arquivo)
    conteudo = arquivo.read()
    if formato == "xlsx":
        linhas = ler_xlsx(conteudo, ano_do_nome(arquivo.name))
    else:
        texto = _texto(conteudo)
        linhas = ler_ofx(texto) if formato == "ofx" else ler_csv(texto)
    if not linhas:
        raise ErroLeitura(NENHUM_LANCAMENTO)
    return formato, linhas
