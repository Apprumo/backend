from django.urls import path
from rest_framework import routers

from apps.amigos.views.amigos import (
    AmigosViewSet,
    CompartilhadasViewSet,
    ConvitesViewSet,
    SimularDivisaoViewSet,
)

router_amigos = routers.DefaultRouter()
router_amigos.include_root_view = False
router_amigos.register(r"amigos/convites", ConvitesViewSet, basename="convites")
router_amigos.register(r"amigos", AmigosViewSet, basename="amigos")
router_amigos.register(
    r"compartilhadas", CompartilhadasViewSet, basename="compartilhadas"
)

urlpatterns = [
    path(
        "despesas/simular-divisao/",
        SimularDivisaoViewSet.as_view({"post": "create"}),
        name="despesas-simular-divisao",
    ),
    *router_amigos.urls,
]
