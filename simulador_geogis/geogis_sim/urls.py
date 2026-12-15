from django.contrib import admin
from django.urls import include, path

from forest.views import login_simulado, raiz

admin.site.site_header = "Geogis Administration"
admin.site.site_title = "Geogis Administration (simulado)"
admin.site.index_title = "Site administration"

urlpatterns = [
    path("", raiz, name="raiz"),
    path("admin/", admin.site.urls),
    path("auth/login/", login_simulado, name="auth-login"),
    path("forest/", include("forest.urls")),
]
