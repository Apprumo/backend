from django.urls import path
from rest_framework import routers

from apps.investimentos.views.investimentos import (
    DemonstrativoViewSet,
    InvestimentoViewSet,
)

router_investimentos = routers.DefaultRouter()
router_investimentos.include_root_view = False
router_investimentos.register(
    r"investimentos", InvestimentoViewSet, basename="investimentos"
)

urlpatterns = [
    path(
        "investimentos/demonstrativo/",
        DemonstrativoViewSet.as_view({"get": "list"}),
        name="investimentos-demonstrativo",
    ),
    *router_investimentos.urls,
]
