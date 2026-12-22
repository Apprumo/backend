from rest_framework import routers

from apps.emprestimos.views.emprestimos import EmprestimoViewSet

router_emprestimos = routers.DefaultRouter()
router_emprestimos.include_root_view = False
router_emprestimos.register(
    r"emprestimos", EmprestimoViewSet, basename="emprestimos"
)

urlpatterns = [*router_emprestimos.urls]
