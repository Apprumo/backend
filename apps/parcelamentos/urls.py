from django.urls import path

from apps.parcelamentos.views.parcelas import ParcelaViewSet, SimulacaoParcelasViewSet

urlpatterns = [
    path(
        "despesas/<uuid:despesa_id>/parcelas/",
        ParcelaViewSet.as_view({"get": "list"}),
        name="parcelas",
    ),
    path(
        "despesas/<uuid:despesa_id>/parcelas/pagar-proxima/",
        ParcelaViewSet.as_view({"post": "pagar_proxima"}),
        name="parcelas-pagar-proxima",
    ),
    path(
        "despesas/<uuid:despesa_id>/parcelas/desfazer-ultima/",
        ParcelaViewSet.as_view({"post": "desfazer_ultima"}),
        name="parcelas-desfazer-ultima",
    ),
    path(
        "parcelamentos/simular/",
        SimulacaoParcelasViewSet.as_view({"post": "create"}),
        name="parcelamentos-simular",
    ),
]
