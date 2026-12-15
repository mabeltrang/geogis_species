"""Pruebas del GeoGIS simulado: verifican que responda como dice la documentación."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from rest_framework.test import APITestCase

from forest.models import FamilySpecie, Specie

TECTONA = "/forest/specie/Tectona%20grandis/"


class ApiGeoGISSimuladaTests(APITestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        call_command("cargar_semilla", verbosity=0)

    def setUp(self) -> None:
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {settings.SIM_TOKEN}")

    def test_semilla_carga_225_especies_y_54_familias(self) -> None:
        self.assertEqual(Specie.objects.count(), 225)
        self.assertEqual(FamilySpecie.objects.count(), 54)

    def test_sin_token_responde_401(self) -> None:
        self.client.credentials()
        self.assertEqual(self.client.get("/forest/specie/").status_code, 401)

    def test_token_equivocado_responde_401(self) -> None:
        self.client.credentials(HTTP_AUTHORIZATION="Bearer otro")
        self.assertEqual(self.client.get("/forest/specie/").status_code, 401)

    def test_acepta_x_api_key(self) -> None:
        self.client.credentials(HTTP_X_API_KEY=settings.SIM_TOKEN)
        self.assertEqual(self.client.get("/forest/specie/").status_code, 200)

    def test_lista_paginada_como_la_documentacion(self) -> None:
        r = self.client.get("/forest/specie/").json()
        self.assertEqual(r["count"], 225)
        self.assertEqual(len(r["results"]), 30)
        self.assertIn("page=2", r["next"])
        r = self.client.get("/forest/specie/?page_size=200").json()
        self.assertEqual(len(r["results"]), 200)

    def test_busqueda_por_nombre_cientifico_y_comun(self) -> None:
        r = self.client.get("/forest/specie/?scientific_name=Tectona grandis").json()
        self.assertEqual([e["scientific"] for e in r["results"]], ["Tectona grandis"])
        r = self.client.get("/forest/specie/?scientific_name=No existe").json()
        self.assertEqual(r["results"], [])
        r = self.client.get("/forest/specie/?common_name=Roble").json()
        self.assertGreaterEqual(r["count"], 1)

    def test_familias(self) -> None:
        r = self.client.get("/forest/family-specie/").json()
        self.assertEqual(r["count"], 54)
        self.assertEqual(set(r["results"][0]), {"id", "name"})

    def test_patch_parcial(self) -> None:
        r = self.client.patch(TECTONA, {"uicn": "Peligro (EN)"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Specie.objects.get(pk="Tectona grandis").uicn, "Peligro (EN)")

    def test_patch_con_texto_invalido_responde_400(self) -> None:
        r = self.client.patch(TECTONA, {"uicn": "Endangered"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_patch_especie_inexistente_responde_404(self) -> None:
        r = self.client.patch("/forest/specie/No%20existe/", {"uicn": "Peligro (EN)"}, format="json")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.json(), {"detail": "No Specie matches the given query."})

    def _nueva(self, familia: int) -> dict[str, object]:
        return {
            "scientific": "Especie nueva", "common": "Prueba", "division": "Tracheophyta",
            "clase": "Magnoliopsida", "order": "Fabales", "gender": "Especie",
            "cites": "No aplica", "uicn": "Preocupación menor (LC)", "mads": "No aplica (NA)",
            "uso": "Otro", "distribution": "Restringida", "family": familia, "veda": None,
        }

    def test_crear_especie(self) -> None:
        fam = FamilySpecie.objects.get(name="Fabaceae").id
        r = self.client.post("/forest/specie/", self._nueva(fam), format="json")
        self.assertEqual(r.status_code, 201)

    def test_crear_duplicada_responde_400_con_mensaje_real(self) -> None:
        fam = FamilySpecie.objects.get(name="Fabaceae").id
        cuerpo = {**self._nueva(fam), "scientific": "Tectona grandis"}
        r = self.client.post("/forest/specie/", cuerpo, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json(), {"scientific": ["specie with this Nombre científico already exists."]})

    def test_crear_con_familia_inexistente_responde_400(self) -> None:
        r = self.client.post("/forest/specie/", self._nueva(99999), format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("family", r.json())

    def test_no_se_puede_borrar(self) -> None:
        self.assertEqual(self.client.delete(TECTONA).status_code, 405)

    def test_api_no_crea_familias(self) -> None:
        r = self.client.post("/forest/family-specie/", {"name": "Nueva"}, format="json")
        self.assertEqual(r.status_code, 405)


class LoginSimuladoTests(APITestCase):
    def setUp(self) -> None:
        get_user_model().objects.create_user("miguel", password="clave-de-prueba-123")

    def test_login_correcto_devuelve_access(self) -> None:
        r = self.client.post(
            "/auth/login/", {"username": "miguel", "password": "clave-de-prueba-123"}, format="json"
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["access"], settings.SIM_TOKEN)

    def test_login_incorrecto_responde_401(self) -> None:
        r = self.client.post("/auth/login/", {"username": "miguel", "password": "x"}, format="json")
        self.assertEqual(r.status_code, 401)
