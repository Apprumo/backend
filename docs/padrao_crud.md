# Padrão CRUD — código por arquivo

Este documento define o padrão **obrigatório** para código novo neste repositório.
Código legado pode ainda usar `APIView`, `fields = '__all__'` ou vários models no mesmo arquivo; **código novo não deve copiar isso**.

Invariantes: `usuario=request.user`, sem `usuario_id` no body, exclusão lógica, `Decimal` em dinheiro (`AGENTS.md`, `docs/permissoes.md`).

---

## 1. Estrutura de arquivos

Tudo é **por arquivo**, não por módulo único. Pastas por tipo e, dentro de cada pasta, **um arquivo por recurso**.

Não criar `views.py`, `serializers.py`, `models.py`, `helpers.py`, `tests.py` nem `enums.py` na raiz da app para código novo. Não juntar vários recursos no mesmo arquivo.

```text
apps/financeiro/
    views/
        __init__.py
        despesas.py
        rendas.py
    serializers/
        __init__.py
        despesas.py
        rendas.py
    models/
        __init__.py
        despesas.py          # somente class Despesa
        rendas.py
    enums/
        __init__.py
        tipo_renda.py        # somente o TextChoices desse conceito
    helpers/
        __init__.py
        despesas.py
    services/
    tests/
        __init__.py
        test_despesas.py
        test_rendas.py
    urls.py
```

| Pasta           | Conteúdo                         | Arquivo                         |
| --------------- | -------------------------------- | ------------------------------- |
| `views/`        | um `ViewSet`                     | `views/despesas.py`             |
| `serializers/`  | um serializer                    | `serializers/despesas.py`       |
| `models/`       | um model concreto                | `models/despesas.py`            |
| `enums/`        | um `TextChoices`                 | `enums/tipo_renda.py`           |
| `helpers/`      | helpers daquele recurso          | `helpers/despesas.py`           |
| `tests/`        | testes daquele recurso           | `tests/test_despesas.py`        |

Se listagem e detalhe tiverem serializers diferentes: `despesas.py` e `despesas_list.py`. A mesma regra vale para helpers, filters e testes.

Cada pasta é um pacote (`__init__.py`). `models/__init__.py` reexporta as classes (`from apps.financeiro.models.despesas import Despesa`).

Entidades de domínio herdam `ModeloPadrao` (`apps/comum/models/padrao.py`).

Registro no router:

```python
from rest_framework import routers

from apps.financeiro.views.despesas import DespesaViewSet

router_financeiro = routers.DefaultRouter()
router_financeiro.register(
    r"despesas",
    DespesaViewSet,
    basename="despesas",
)
```

| Método HTTP | Método da view   | URL                 |
| ----------- | ---------------- | ------------------- |
| `GET`       | `list`           | `/despesas/`        |
| `POST`      | `create`         | `/despesas/`        |
| `GET`       | `retrieve`       | `/despesas/{pk}/`   |
| `PUT`       | `update`         | `/despesas/{pk}/`   |
| `PATCH`     | `partial_update` | `/despesas/{pk}/`   |
| `DELETE`    | `destroy`        | `/despesas/{pk}/`   |

`DELETE` é exclusão lógica (`excluido=True`). Proibido `QuerySet.delete()`.

Auth e verbos que não são CRUD usam `path(...)` + `ViewSet.as_view(...)` ou `@action` (`docs/api_rest.md`).

---

## 2. View

A view fica em `views/<recurso>.py`. Helpers em `helpers/<recurso>.py`. Sem função auxiliar no arquivo da view.

### 2.1 Assinatura

```python
class NomeViewSet(viewsets.ViewSet, generics.GenericAPIView):
    serializer_class = NomeSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (JWTAuthentication, SessionAuthentication)
```

- Nome: `{Recurso}ViewSet`.
- Herança **exata**: `viewsets.ViewSet, generics.GenericAPIView`.
- **Não declarar `queryset`.** Filtrar no método com `usuario=request.user` e `excluido=False` (via manager `objects`).
- Auth: Simple JWT + `SessionAuthentication`.
- Permissão padrão: `IsAuthenticated`. Públicos (cadastro, login): `AllowAny`.
- Proibido `ModelViewSet`.

### 2.2 CRUD sem `@action`

| Operação       | Método           | HTTP    |
| -------------- | ---------------- | ------- |
| Listar         | `list`           | `GET`   |
| Criar          | `create`         | `POST`  |
| Detalhe        | `retrieve`       | `GET`   |
| Substituir     | `update`         | `PUT`   |
| Editar parcial | `partial_update` | `PATCH` |
| Remover        | `destroy`        | `DELETE` (lógico) |

### 2.3 `@action`

Só se a URL sair do CRUD (verbo de negócio, rota aninhada). Sempre com `url_path` e `@extend_schema`.

### 2.4 Log

```python
import logging

logger = logging.getLogger(__name__)
```

- `logger.info` — operação concluída.
- `logger.warning` — não encontrado, validação recusada.
- `logger.exception` — erro inesperado. Sem `except:` vazio.
- Sem senha, token ou payload financeiro completo no log.

Não há tabela de auditoria. O log da aplicação é a trilha operacional.

### 2.5 Swagger

Todo método exposto com `@extend_schema` (`request`, `responses`, `OpenApiParameter`).

### 2.6 Persistência

Toda resposta JSON inclui `mensagem` para o cliente. Import: `from apps.comum.helpers.resposta import resposta_ok, resposta_erro`.

- Validação: `return resposta_erro("Dados inválidos.", 400, serializer.errors)`.
- Sucesso: `return resposta_ok("...", dados)` — sempre JSON com `mensagem`. Não usar 204.
- 404 / 401: `{"mensagem": "..."}` (`resposta_erro`).
- Exceções do DRF (não autenticado, etc.): `apps.comum.helpers.excecoes.tratar_excecao` troca `detail` por `mensagem`.
- Mais de um write: `transaction.atomic()`.
- **Create:** `serializer.save(usuario=request.user, criado_por=request.user)`. Não setar `atualizado_por` / `atualizado_em`.
- **Update:** `serializer.save(atualizado_por=request.user)`.
- Nunca aceitar `usuario` / `usuario_id` / `criado_por` do cliente.

---

## 3. Model padrão

Toda entidade de domínio herda `ModeloPadrao`. Não redefinir esses campos no model filho.

```python
from apps.comum.models.padrao import ModeloPadrao


class Despesa(ModeloPadrao):
    descricao = models.CharField(max_length=255)
    ...
```

Campos da classe base:

- `id` (UUID)
- `criado_em` (`auto_now_add`)
- `criado_por` (FK usuário, nulo só no primeiro instante do cadastro)
- `atualizado_em` / `atualizado_por` (nulos na criação; preenchidos só em edição)
- `excluido` (bool, default `False`)
- `excluido_em` / `excluido_por`

`objects` omite `excluido=True`. `todos` devolve inclusive excluídos. `delete()` levanta `ExclusaoFisicaProibida`. Use `excluir_logicamente(por=request.user)`.

Um model concreto por arquivo. Model abstrato compartilhado só em `apps/comum/models/padrao.py`.

---

## 4. Enums

Um `TextChoices` por arquivo em `enums/<nome>.py`. O model importa o enum; não aninhar `class Tipo(models.TextChoices)` dentro do model se o enum for público.

```python
from django.db import models


class TipoRenda(models.TextChoices):
    SALARIO = "salario", "Salário"
    EXTRA = "extra", "Extra"
```

---

## 5. Serializers

Um arquivo por serializer. Import: `from apps.financeiro.serializers.despesas import DespesaSerializer`.

**Proibido `fields = '__all__'`.** Sempre listar campos. Não expor `usuario`, `criado_por`, `atualizado_por`, `excluido`, `excluido_em`, `excluido_por` para o cliente gravar.

### 5.1 ModelSerializer — contrato 1:1 com o model

```python
class DespesaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Despesa
        fields = [
            "id",
            "descricao",
            "valor",
            "data_vencimento",
            "criado_em",
        ]
        read_only_fields = ["id", "criado_em"]
```

### 5.2 ModelSerializer — resposta montada (`to_representation`)

Quando a API devolve formato aninhado (não 1:1), um arquivo só para esse contrato. `Meta.fields` lista as chaves **devolvidas**. `to_representation` monta o dict.

```python
class DespesaDetalheSerializer(serializers.ModelSerializer):
    class Meta:
        model = Despesa
        fields = [
            "id",
            "descricao",
            "valor",
            "categoria",
        ]

    def to_representation(self, instance):
        categoria = None
        if instance.categoria_id:
            categoria = {
                "id": instance.categoria.id,
                "nome": instance.categoria.nome,
            }
        return {
            "id": instance.id,
            "descricao": instance.descricao,
            "valor": instance.valor,
            "categoria": categoria,
        }
```

### 5.3 Serializer puro — ação / payload que não é um model

```python
class AtualizaCategoriaSerializer(serializers.Serializer):
    categoria_id = serializers.UUIDField()
    despesa_ids = serializers.ListField(child=serializers.UUIDField())
```

Validação de campo: `validate_<campo>`. Cruzada: `validate`. Saldo não entra no serializer.

---

## 6. Testes

Um arquivo `tests/test_<recurso>.py` por recurso (model, endpoint ou enum). Nome: `test_<comportamento_em_portugues>`.

Obrigatório em endpoint autenticado: caso positivo + isolamento (`test_usuario_nao_acessa_*`).

Cálculo: `Decimal`, não `float`.

---

## 7. Exemplo de view (create só com trilha de criação)

```python
despesa = serializer.save(
    usuario=request.user,
    criado_por=request.user,
)
```

Edição:

```python
despesa = serializer.save(atualizado_por=request.user)
```

---

## 8. Checklist de PR

- [ ] Pastas: `views/`, `serializers/`, `models/`, `tests/` (e `enums/`, `helpers/` se existirem)
- [ ] Um arquivo por recurso — sem `models.py` / `views.py` / `serializers.py` único na raiz
- [ ] Model herda `ModeloPadrao`; um model por arquivo
- [ ] Enum em `enums/` se houver `TextChoices`
- [ ] Teste em `tests/test_<recurso>.py`
- [ ] `class NomeViewSet(viewsets.ViewSet, generics.GenericAPIView)`
- [ ] Sem `queryset` na classe
- [ ] Create só `criado_por` / `criado_em`; update preenche `atualizado_por`
- [ ] `@extend_schema` + `logger` em todo endpoint
- [ ] Serializer com `fields` explícito — nunca `'__all__'`
- [ ] Auth JWT + Session
- [ ] Filtro `usuario=request.user`; exclusão lógica; sem hard delete
