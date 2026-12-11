from django.urls import path
from rest_framework import routers

from apps.importacoes.views.importacoes import (
    BancosViewSet,
    ImportacaoViewSet,
    ModeloPlanilhaViewSet,
)

router_importacoes = routers.DefaultRouter()
router_importacoes.include_root_view = False
router_importacoes.register(r"importacoes", ImportacaoViewSet, basename="importacoes")

urlpatterns = [
    path(
        "importacoes/bancos/",
        BancosViewSet.as_view({"get": "list"}),
        name="importacoes-bancos",
    ),
    path(
        "importacoes/modelos/",
        ModeloPlanilhaViewSet.as_view({"get": "list"}),
        name="importacoes-modelos",
    ),
    path(
        "importacoes/modelos/<uuid:pk>/",
        ModeloPlanilhaViewSet.as_view({"delete": "destroy"}),
        name="importacoes-modelo",
    ),
    *router_importacoes.urls,
]
