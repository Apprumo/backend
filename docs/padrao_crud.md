# Padrão CRUD — Views e Serializers

Este documento define o padrão **obrigatório** para novos endpoints REST neste repositório.
Código legado pode ainda usar `APIView`, `@action` para `cadastrar`/`listar`/`editar` e `fields = '__all__'`; **código novo não deve copiar isso**.

Invariantes do Apprumo continuam valendo: `usuario=request.user`, sem `usuario_id` no body, exclusão lógica, `Decimal` em dinheiro (`AGENTS.md`, `docs/permissoes.md`).

---

## 1. Estrutura de arquivos

Tudo é **por arquivo**, não por módulo único. Dentro da app existem pastas por tipo (`views/`, `serializers/`, `helpers/`, …) e **dentro de cada pasta, um arquivo por recurso**.

Não criar `views.py`, `serializers.py` ou `helpers.py` na raiz da app para código novo. Não juntar vários recursos no mesmo arquivo.

```text
apps/financeiro/
    views/
        __init__.py
        despesas.py            # somente DespesaViewSet
        rendas.py
    serializers/
        __init__.py
        despesas.py            # somente o serializer desse recurso
        rendas.py
    helpers/
        __init__.py
        despesas.py
        rendas.py
    services/                  # regra de negócio / saldo (não misturar com helper HTTP)
    urls.py
    models.py
```

Pastas padrão:

| Pasta           | Conteúdo                                      | Arquivo                    |
| --------------- | --------------------------------------------- | -------------------------- |
| `views/`        | um `ViewSet`                                  | `views/despesas.py`        |
| `serializers/`  | um serializer (ou o contrato daquele recurso) | `serializers/despesas.py`  |
| `helpers/`      | funções auxiliares daquele recurso            | `helpers/despesas.py`      |

Se listagem e detalhe tiverem serializers diferentes, **arquivos separados**: `despesas.py` e `despesas_list.py`. A mesma regra vale para helpers, filters, etc.: um arquivo por responsabilidade.

Cada pasta é um pacote Python (`__init__.py`). O nome do arquivo é o do recurso em `snake_case`, igual ao da classe.

Registro no router (import pelo arquivo da pasta `views/`):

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

URLs geradas pelo CRUD padrão (`basename` + métodos do `ViewSet`):

| Método HTTP | Método da view   | URL                 |
| ----------- | ---------------- | ------------------- |
| `GET`       | `list`           | `/despesas/`        |
| `POST`      | `create`         | `/despesas/`        |
| `GET`       | `retrieve`       | `/despesas/{pk}/`   |
| `PUT`       | `update`         | `/despesas/{pk}/`   |
| `PATCH`     | `partial_update` | `/despesas/{pk}/`   |
| `DELETE`    | `destroy`        | `/despesas/{pk}/`   |

`DELETE` é exclusão lógica (`excluido_em`). Proibido `QuerySet.delete()` em entidade de domínio (`docs/auditoria.md`).

Auth e outros verbos que **não** são recurso CRUD (`/auth/login/`, `/auth/recuperacao/confirmar/`) usam `path(...)` + `ViewSet.as_view({"post": "create"})` (ou `@action`) para não inventar `GET`/`{pk}/` no contrato (`docs/api_rest.md`).

---

## 2. View

A view fica em `views/<recurso>.py`. Helpers desse recurso, se existirem, ficam em `helpers/<recurso>.py`. Não colocar função auxiliar no arquivo da view.

### 2.1 Assinatura e atributos de classe

Toda view **tem** que seguir este formato:

```python
class NomeViewSet(viewsets.ViewSet, generics.GenericAPIView):
    serializer_class = NomeSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (JWTAuthentication, SessionAuthentication)
```

Regras:

- Nome: `{Recurso}ViewSet`.
- Herança **exata**: `viewsets.ViewSet, generics.GenericAPIView`.
- Declarar `serializer_class` e `permission_classes` no início da classe.
- **Não declarar `queryset`.** Filtrar/obter objetos dentro do método, sempre com `usuario=request.user` (e `excluido_em` nulo, via manager).
- Auth padrão: `JWTAuthentication` (Simple JWT) + `SessionAuthentication`.
- Permissão padrão: `IsAuthenticated`. Endpoints públicos (cadastro, login) usam `AllowAny` e **mesmo assim** declaram as classes de autenticação.
- Proibido `ModelViewSet` / `ReadOnlyModelViewSet` (eles exigem `queryset`).

### 2.2 Métodos CRUD — sem `@action`

Implementar os métodos nativos do `ViewSet`. **Não** usar `@action` para create, list, retrieve, update, partial_update ou destroy.

| Operação       | Método            | HTTP    |
| -------------- | ----------------- | ------- |
| Listar         | `list`            | `GET`   |
| Criar          | `create`          | `POST`  |
| Detalhe        | `retrieve`        | `GET`   |
| Substituir     | `update`          | `PUT`   |
| Editar parcial | `partial_update`  | `PATCH` |
| Remover        | `destroy`         | `DELETE` (lógico) |

Só implementar os métodos que o contrato pede.

### 2.3 Quando usar `@action`

**Somente** se a URL sair do CRUD acima, por exemplo verbos de negócio (`verificar`, `relatorio`, `exportar`) ou rotas aninhadas.

Nesse caso, documentar a URL com `url_path` e manter `@extend_schema`.

```python
@extend_schema(
    parameters=[
        OpenApiParameter(
            name="id_objetivo",
            description="ID do objetivo.",
            required=True,
            type=str,
            location=OpenApiParameter.PATH,
        ),
    ],
    responses={200: AporteSerializer(many=True), 404: None},
)
@action(
    detail=False,
    methods=["get"],
    url_path="objetivos/(?P<id_objetivo>[^/.]+)/aportes",
)
def listar_por_objetivo(self, request, id_objetivo=None):
    ...
```

### 2.4 Log

Toda view declara o logger no módulo e registra operação, falha de validação e exceção.

```python
import logging

logger = logging.getLogger(__name__)
```

- `logger.info` — operação concluída (cadastro, edição, listagem).
- `logger.warning` — recurso não encontrado, validação de negócio recusada.
- `logger.exception` — erro inesperado (já inclui traceback). **Não** usar `except:` vazio.

### 2.5 Swagger (`drf-spectacular`)

**Todo** método exposto precisa de `@extend_schema` descrevendo o que entra e o que sai:

- query/path: `OpenApiParameter`
- body: `request=Serializer`
- respostas: `responses={status: Serializer ou None}`

Não deixar o schema “adivinhar”. Se o endpoint filtra por query string, listar cada parâmetro.

### 2.6 Respostas e persistência

- Sucesso: corpo definido em `docs/api_rest.md` (serializer; `{'message': ...}` só se o contrato pedir).
- Validação: `return Response(serializer.errors, status=400)`.
- Não encontrado: `404` com `{'detail': '...'}` (ou a chave que o contrato fixar).
- Cadastro/edição em `transaction.atomic()` quando houver mais de um write.
- `serializer.save(usuario=request.user)` — nunca aceitar `usuario` / `usuario_id` do cliente.
- Auditoria e timestamps: `criado_por` / `atualizado_por` na view ou no serviço, não no payload.

### 2.7 Isolamento

Dentro de `list` / `retrieve` / `update` / `destroy`:

```python
Despesa.objects.filter(pk=pk, usuario=request.user)
```

Recurso de outro usuário → 404 (não 200 vazio com dado alheio). Teste `test_usuario_nao_acessa_*`.

---

## 3. Exemplo completo de view

```python
import logging

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication

from apps.financeiro.models import Despesa
from apps.financeiro.serializers.despesas import DespesaSerializer

logger = logging.getLogger(__name__)


class DespesaViewSet(viewsets.ViewSet, generics.GenericAPIView):
    serializer_class = DespesaSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = (JWTAuthentication, SessionAuthentication)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="search",
                description="Texto de pesquisa.",
                required=False,
                type=str,
                location=OpenApiParameter.QUERY,
            ),
        ],
        responses={200: DespesaSerializer(many=True)},
    )
    def list(self, request):
        despesas = Despesa.objects.filter(usuario=request.user).order_by(
            "-criado_em"
        )
        busca = request.query_params.get("search")
        if busca:
            despesas = despesas.filter(descricao__icontains=busca)

        serializer = self.get_serializer(despesas, many=True)
        logger.info("Listagem de despesas. total=%s", len(serializer.data))
        return Response(serializer.data)

    @extend_schema(
        request=DespesaSerializer,
        responses={201: DespesaSerializer, 400: None},
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.warning(
                "Cadastro de despesa inválido. errors=%s", serializer.errors
            )
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        despesa = serializer.save(
            usuario=request.user,
            criado_por=request.user,
            atualizado_por=request.user,
        )
        logger.info("Despesa cadastrada. id=%s", despesa.pk)
        return Response(
            self.get_serializer(despesa).data,
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(responses={200: DespesaSerializer, 404: None})
    def retrieve(self, request, pk=None):
        despesa = Despesa.objects.filter(pk=pk, usuario=request.user).first()
        if despesa is None:
            logger.warning("Despesa não encontrada. pk=%s", pk)
            return Response(
                {"detail": "Despesa não encontrada."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(self.get_serializer(despesa).data)
```

---

## 4. Serializers

O serializer vive em `serializers/<recurso>.py`, **um arquivo por serializer**. A view importa de `apps.<app>.serializers.<recurso>`.

```python
from apps.financeiro.serializers.despesas import DespesaSerializer
```

### 4.1 Nunca `fields = '__all__'`

**Proibido.** Sempre listar os campos explicitamente.

Motivos: o schema do Swagger, o payload de escrita e a resposta passam a ser controlados; campo novo no model não vaza sozinho para a API.

```python
# ERRADO
class Meta:
    model = Despesa
    fields = "__all__"

# CERTO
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

### 4.2 Regras

- Um serializer por formato de entrada/saída (`List`, `Write`, `Detail`) se os campos forem diferentes.
- Declarar no `Meta.fields` **todos** os campos que a API lê ou devolve.
- FK: na escrita, `PrimaryKeyRelatedField` / campo do model; na leitura, devolver o `id`.
- Não colocar `usuario`, `usuario_id`, `criado_por`, `atualizado_por`, `excluido_em` no payload do cliente.
- Validação de campo: `validate_<campo>`. Validação cruzada: `validate`.
- `to_representation` só quando o formato não é 1:1 com o model.
- Cálculo de saldo **não** entra no serializer — serviço em `apps/financeiro`.

### 4.3 Exemplo

```python
from rest_framework import serializers

from apps.financeiro.models import Despesa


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

    def validate_valor(self, value):
        if value <= 0:
            raise serializers.ValidationError("O valor deve ser maior que zero.")
        return value
```

Se listagem e detalhe divergirem, arquivos distintos:

```text
serializers/despesas.py       # DespesaSerializer (create/retrieve/update)
serializers/despesas_list.py  # DespesaListSerializer
```

A view aponta `serializer_class` para o de escrita/detalhe. No `list`, importa o de listagem (ou sobrescreve `get_serializer_class` **sem** usar `queryset`).

---

## 5. Checklist de PR

- [ ] Pastas da app: `views/`, `serializers/`, `helpers/` (e outras se existirem)
- [ ] Um arquivo por recurso em cada pasta — sem `views.py` / `serializers.py` único na raiz
- [ ] Uma única classe `*ViewSet` no arquivo da view
- [ ] `class NomeViewSet(viewsets.ViewSet, generics.GenericAPIView)`
- [ ] `serializer_class` e `permission_classes` no topo; **sem** `queryset`
- [ ] CRUD nos métodos `list` / `create` / `retrieve` / `update` / `partial_update` / `destroy`
- [ ] `@action` só se a URL não for CRUD padrão
- [ ] `logger = logging.getLogger(__name__)` e logs nas operações
- [ ] `@extend_schema` em todo endpoint (parâmetros, `request`, `responses`)
- [ ] Serializer com lista explícita de `fields` — nunca `'__all__'`
- [ ] Auth `JWTAuthentication` + `SessionAuthentication`
- [ ] 400 com `serializer.errors`; 404 quando o recurso da URL não existe
- [ ] Filtro `usuario=request.user`; teste de isolamento
- [ ] Sem hard delete
