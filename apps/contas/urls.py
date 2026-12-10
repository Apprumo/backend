from rest_framework import routers

from apps.contas.views.contas import ContaBancariaViewSet

router_contas = routers.DefaultRouter()
router_contas.include_root_view = False
router_contas.register(
    r"contas-bancarias", ContaBancariaViewSet, basename="contas-bancarias"
)

urlpatterns = router_contas.urls
