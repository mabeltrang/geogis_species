from rest_framework.pagination import PageNumberPagination


class PaginacionGeoGIS(PageNumberPagination):
    """Igual que la documentación: `page` y `page_size`, 30 por página por defecto."""

    page_size = 30
    page_size_query_param = "page_size"
    max_page_size = 1000
