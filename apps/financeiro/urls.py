from django.urls import path
from rest_framework import routers

from apps.financeiro.views.categorias import CategoriaViewSet
from apps.financeiro.views.despesas import DespesaViewSet
from apps.financeiro.views.rendas import RendaViewSet
from apps.financeiro.views.resumo_mes import ResumoMesViewSet

router_financeiro = routers.DefaultRouter()
router_financeiro.include_root_view = False
router_financeiro.register(r"categorias", CategoriaViewSet, basename="categorias")
router_financeiro.register(r"despesas", DespesaViewSet, basename="despesas")
router_financeiro.register(r"rendas", RendaViewSet, basename="rendas")

urlpatterns = [
    path(
        "resumo-mes/",
        ResumoMesViewSet.as_view({"get": "list"}),
        name="resumo-mes",
    ),
    *router_financeiro.urls,
]
