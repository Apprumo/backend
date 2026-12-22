from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("apps.autenticacao.urls")),
    path("api/v1/", include("apps.financeiro.urls")),
    path("api/v1/", include("apps.cartoes.urls")),
    path("api/v1/", include("apps.parcelamentos.urls")),
    path("api/v1/", include("apps.objetivos.urls")),
    path("api/v1/", include("apps.investimentos.urls")),
    path("api/v1/", include("apps.painel.urls")),
    path("api/v1/", include("apps.amigos.urls")),
    path("api/v1/", include("apps.contas.urls")),
    path("api/v1/", include("apps.importacoes.urls")),
    path("api/v1/", include("apps.notificacoes.urls")),
    path("api/v1/", include("apps.emprestimos.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
]

if settings.DEBUG:
    # Produção serve `media/` por fora do Django (ou não persiste — docs/hospedagem.md).
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
