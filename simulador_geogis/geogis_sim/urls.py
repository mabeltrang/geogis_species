from django.contrib import admin
from django.urls import include, path

from forest.views import login_simulado

admin.site.site_header = "Geogis Administration (SIMULADO)"
admin.site.site_title = "Geogis simulado"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("auth/login/", login_simulado, name="auth-login"),
    path("forest/", include("forest.urls")),
]
