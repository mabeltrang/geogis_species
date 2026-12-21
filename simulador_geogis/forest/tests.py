"""Pruebas del GeoGIS simulado: verifican que responda como dice la documentación."""
import tempfile
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient, APITestCase

from forest.models import Corporation, FamilySpecie, ProhibitedSpecie, Specie, VedaCar
from forest.sincronizacion import (
    ARCHIVO_CORPORACIONES,
    ARCHIVO_ESPECIES,
    ARCHIVO_VEDAS,
    ARCHIVO_VEDAS_CAR,
    Accion,
    sincronizar,
)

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

    def test_401_con_el_formato_del_real(self) -> None:
        self.client.credentials()
        for ruta in ("/", "/forest/specie/"):
            r = self.client.get(ruta)
            self.assertEqual(r.status_code, 401)
            cuerpo = r.json()
            self.assertEqual(set(cuerpo), {"title", "detail", "status_code", "code", "errors", "uuid"})
            self.assertEqual((cuerpo["title"], cuerpo["code"]), ("Autenticacion fallida", "authentication_failed"))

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


COLUMNAS_PUBLICADO = (
    "scientific,common,division,clase,order,gender,cites,uicn,mads,uso,distribution,family,veda"
)


class SincronizacionPublicadoTests(TestCase):
    """La sincronización respeta el contrato de publicado/LEEME_para_GeoGIS.md."""

    def setUp(self) -> None:
        self.carpeta = Path(tempfile.mkdtemp())
        fam = FamilySpecie.objects.create(name="Lamiaceae")
        Specie.objects.create(
            scientific="Tectona grandis", common="Teca", division="Magnoliophyta", clase="",
            order="Lamiales", gender="Tectona", cites="No aplica", uicn="Preocupación menor (LC)",
            mads="No aplica (NA)", uso="Actividades productivas", distribution="Cosmopolita", family=fam,
        )
        filas = [
            "Tectona grandis,Otro nombre,Tracheophyta,Magnoliopsida,Lamiales,Tectona,No aplica,"
            "Peligro (EN),No aplica (NA),Otro,Endémica,Lamiaceae,",
            "Quercus humboldtii,Roble,Tracheophyta,Magnoliopsida,Fagales,Quercus,No aplica,"
            "Vulnerable (VU),Vulnerable (VU),,,Fagaceae,Quercus humboldtii",
        ]
        (self.carpeta / ARCHIVO_ESPECIES).write_text(
            "\n".join([COLUMNAS_PUBLICADO, *filas]) + "\n", encoding="utf-8")
        (self.carpeta / ARCHIVO_VEDAS).write_text(
            "scientific,synonymous,category,level,entity,validity\n"
            "Quercus humboldtii,,VU,NAC,INDERENA,IND\n", encoding="utf-8")

    def test_simulacro_no_cambia_nada(self) -> None:
        sincronizar(self.carpeta, aplicar=False, crear_familias=True)
        self.assertEqual(Specie.objects.count(), 1)
        self.assertEqual(ProhibitedSpecie.objects.count(), 0)

    def test_el_repo_reemplaza_todos_los_campos(self) -> None:
        sincronizar(self.carpeta, aplicar=True, crear_familias=False)
        teca = Specie.objects.get(pk="Tectona grandis")
        self.assertEqual((teca.uicn, teca.division, teca.clase), ("Peligro (EN)", "Tracheophyta", "Magnoliopsida"))
        self.assertEqual((teca.common, teca.uso, teca.distribution), ("Otro nombre", "Otro", "Endémica"))

    def test_lo_que_no_esta_en_el_repo_no_se_borra_y_se_reporta(self) -> None:
        Specie.objects.create(scientific="Pinus patula", common="Pino", family=FamilySpecie.objects.get())
        reg = sincronizar(self.carpeta, aplicar=True, crear_familias=False)
        self.assertTrue(Specie.objects.filter(pk="Pinus patula").exists())
        self.assertIn(("Pinus patula", Accion.NO_ESTA_EN_REPO, "", "", ""), reg.filas)

    def test_familia_inexistente_se_salta(self) -> None:
        reg = sincronizar(self.carpeta, aplicar=True, crear_familias=False)
        self.assertFalse(Specie.objects.filter(pk="Quercus humboldtii").exists())
        self.assertEqual(reg.contar(Accion.SALTADA), 1)

    def test_crea_con_familia_y_veda_y_es_idempotente(self) -> None:
        sincronizar(self.carpeta, aplicar=True, crear_familias=True)
        roble = Specie.objects.get(pk="Quercus humboldtii")
        self.assertEqual((roble.family.name, roble.veda_id), ("Fagaceae", "Quercus humboldtii"))
        segunda = sincronizar(self.carpeta, aplicar=True, crear_familias=True)
        self.assertEqual(segunda.filas, [])

    def test_vedas_por_car_se_enlazan_a_la_especie_y_es_idempotente(self) -> None:
        (self.carpeta / ARCHIVO_CORPORACIONES).write_text(
            "nomenclature,name,nit\nCDMB,Corporación de la Meseta de Bucaramanga,\n", encoding="utf-8")
        (self.carpeta / ARCHIVO_VEDAS_CAR).write_text(
            "car,fragmento,alcance,scientific,nombre_comun,norma,tipo,nota\n"
            "CDMB,tectona grandis,especie,Tectona grandis,Teca,Acuerdo 1,total,\n"
            "CDMB,aniba,genero,,Comino,Acuerdo 1,total,\n"
            "CORNARE,cedrela,genero,,Cedro,Acuerdo 2,total,\n", encoding="utf-8")
        reg = sincronizar(self.carpeta, aplicar=True, crear_familias=False)
        cdmb = Corporation.objects.get(nomenclature="CDMB")
        self.assertEqual(cdmb.vedas_car.count(), 2)
        self.assertEqual(VedaCar.objects.get(fragmento="tectona grandis").specie_id, "Tectona grandis")
        self.assertIsNone(VedaCar.objects.get(fragmento="aniba").specie_id)
        self.assertEqual(reg.contar(Accion.SALTADA), 2)  # Quercus sin familia y la CAR inexistente
        segunda = sincronizar(self.carpeta, aplicar=True, crear_familias=False)
        self.assertEqual([f for f in segunda.filas if f[1] != Accion.SALTADA], [])

    def test_api_veda_car_filtra_por_car_y_especie(self) -> None:
        cdmb = Corporation.objects.create(nomenclature="CDMB", name="CDMB")
        cvc = Corporation.objects.create(nomenclature="CVC", name="CVC")
        VedaCar.objects.create(corporation=cdmb, fragmento="tectona grandis", alcance="especie",
                               specie_id="Tectona grandis", norma="Acuerdo 1")
        VedaCar.objects.create(corporation=cvc, fragmento="aniba", alcance="genero", norma="Acuerdo 2")
        cliente = APIClient()
        cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {settings.SIM_TOKEN}")
        por_car = cliente.get("/forest/veda-car/?car=cdmb").json()
        self.assertEqual([(v["car"], v["specie"]) for v in por_car["results"]], [("CDMB", "Tectona grandis")])
        por_especie = cliente.get("/forest/veda-car/?scientific_name=Tectona grandis").json()
        self.assertEqual(por_especie["count"], 1)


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


class FichaForestalTests(TestCase):
    """Ficha de la especie y columna de conservación (propuesta de aspecto forestal)."""

    def setUp(self) -> None:
        familia = FamilySpecie.objects.create(name="Meliaceae")
        self.especie = Specie.objects.create(
            scientific="Cedrela odorata", common="Cedro", family=familia,
            uicn="Vulnerable (VU)", mads="Peligro (EN)", cites="Apéndice II",
        )
        self.admin = get_user_model().objects.create_superuser("ficha", "ficha@example.com", "clave-de-prueba")
        self.client.force_login(self.admin)

    def test_codigo_de_amenaza(self) -> None:
        from forest.species_sheet import threat_code

        self.assertEqual(threat_code("Peligro crítico (CR)"), "CR")
        self.assertEqual(threat_code("No aplica"), "")
        self.assertEqual(threat_code(None), "")

    def test_insignias_de_la_lista(self) -> None:
        from forest.species_sheet import conservation_badges

        html = conservation_badges(self.especie)
        self.assertIn("UICN VU", html)
        self.assertIn("MADS EN", html)
        self.assertIn("CITES II", html)
        self.assertNotIn("Veda", html)

    def test_ficha_muestra_la_escala_de_la_lista_roja(self) -> None:
        respuesta = self.client.get(f"/admin/forest/specie/{self.especie.pk}/change/")
        self.assertContains(respuesta, "MELIACEAE")
        self.assertContains(respuesta, '<li class="lr-vu activo"', html=False)
        self.assertContains(respuesta, '<li class="lr-en activo"', html=False)
        self.assertContains(respuesta, "Estado de conservación")

    def test_veda_car_por_genero_en_ficha_y_lista(self) -> None:
        Specie.objects.filter(pk=self.especie.pk).update(gender="Cedrela")  # como lo deja la sincronización
        cdmb = Corporation.objects.create(nomenclature="CDMB", name="CDMB")
        VedaCar.objects.create(corporation=cdmb, fragmento="cedrela", alcance="genero", norma="Res. 1986/1984 CDMB")
        ficha = self.client.get(f"/admin/forest/specie/{self.especie.pk}/change/")
        self.assertContains(ficha, "<strong>CDMB</strong>", html=False)
        self.assertContains(self.client.get("/admin/forest/specie/"), "Veda CAR")

    def test_titulos_en_espanol(self) -> None:
        self.assertContains(self.client.get("/admin/forest/specie/"), "<h1>Especies</h1>", html=True)
        self.assertContains(self.client.get("/admin/forest/familyspecie/"), "Amenazadas (VU, EN, CR)")
