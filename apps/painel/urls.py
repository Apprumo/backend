from django.urls import path

from apps.painel.views.painel import PainelViewSet

urlpatterns = [
    path("painel/", PainelViewSet.as_view({"get": "list"}), name="painel"),
]
