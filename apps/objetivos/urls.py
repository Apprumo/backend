from django.urls import path
from rest_framework import routers

from apps.objetivos.views.objetivos import (
    AlvoReservaViewSet,
    ObjetivoViewSet,
    PreviaMediaViewSet,
)
from apps.objetivos.views.planejamento import (
    ConfirmacoesViewSet,
    GuardarTodoMesViewSet,
    SimuladorViewSet,
)

router_objetivos = routers.DefaultRouter()
router_objetivos.include_root_view = False
router_objetivos.register(r"objetivos", ObjetivoViewSet, basename="objetivos")

urlpatterns = [
    path(
        "objetivos/reserva/alvo/",
        AlvoReservaViewSet.as_view({"get": "list"}),
        name="objetivos-reserva-alvo",
    ),
    path(
        "objetivos/media/",
        PreviaMediaViewSet.as_view({"get": "list"}),
        name="objetivos-media",
    ),
    path(
        "objetivos/simular/",
        SimuladorViewSet.as_view({"post": "create"}),
        name="objetivos-simular",
    ),
    path(
        "objetivos/guardar-todo-mes/",
        GuardarTodoMesViewSet.as_view({"get": "retrieve", "patch": "partial_update"}),
        name="objetivos-guardar-todo-mes",
    ),
    path(
        "objetivos/guardar-todo-mes/confirmacoes/",
        ConfirmacoesViewSet.as_view({"get": "list", "post": "create"}),
        name="objetivos-confirmacoes",
    ),
    *router_objetivos.urls,
]
