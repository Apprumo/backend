from rest_framework import routers

from apps.notificacoes.views.notificacoes import NotificacoesViewSet

router_notificacoes = routers.DefaultRouter()
router_notificacoes.include_root_view = False
router_notificacoes.register(
    r"notificacoes", NotificacoesViewSet, basename="notificacoes"
)

urlpatterns = [*router_notificacoes.urls]
