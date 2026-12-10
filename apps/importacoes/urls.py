from django.urls import path
from rest_framework import routers

from apps.importacoes.views.importacoes import BancosViewSet, ImportacaoViewSet

router_importacoes = routers.DefaultRouter()
router_importacoes.include_root_view = False
router_importacoes.register(r"importacoes", ImportacaoViewSet, basename="importacoes")

urlpatterns = [
    path(
        "importacoes/bancos/",
        BancosViewSet.as_view({"get": "list"}),
        name="importacoes-bancos",
    ),
    *router_importacoes.urls,
]
