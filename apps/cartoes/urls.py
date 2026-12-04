from rest_framework import routers

from apps.cartoes.views.cartoes import CartaoViewSet

router_cartoes = routers.DefaultRouter()
router_cartoes.include_root_view = False
router_cartoes.register(r"cartoes", CartaoViewSet, basename="cartoes")

urlpatterns = [*router_cartoes.urls]
