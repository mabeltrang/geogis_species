# GeoGIS API Documentation

**Base URL:** `https://geogis.uner.gy`  
**Version:** 1.0  
**Authentication:** Bearer Token (JWT) — except Shapefile endpoints which use an API Key

---

## Table of Contents

1. [Authentication](#authentication)
2. [Environments](#environments)
3. [Pagination](#pagination)
4. [Endpoints](#endpoints)
   - [Families](#families)
   - [Species](#species)
   - [Protected Species (Vedas)](#protected-species-vedas)
   - [Shapefiles](#shapefiles)
5. [Data Models](#data-models)
6. [Error Reference](#error-reference)

---

## Authentication

### Bearer Token (JWT)

Most endpoints require a JWT in the `Authorization` header.

```
Authorization: Bearer <JWT>
```

Obtain the token through the Auth service and store it in the `JWT` environment variable.

### API Key

Shapefile endpoints use an API key in a custom header instead of JWT.

```
X-API-Key: <your-api-key>
```

---

## Environments

| Environment | Base URL |
|-------------|----------|
| Local       | `http://localhost:8000` |
| Production  | `https://geogis.uner.gy` |

Set the `BASE_GEOGIS` variable in your client to switch between them.

---

## Pagination

All list endpoints return paginated responses.

**Query parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `page` | integer | 1 | Page number |
| `page_size` | integer | 30 | Items per page |

**Response envelope:**

```json
{
  "count": 54,
  "next": "https://geogis.uner.gy/forest/family-specie/?page=3",
  "previous": "https://geogis.uner.gy/forest/family-specie/?page=1",
  "results": []
}
```

---

## Endpoints

### Families

Plant taxonomic families used to classify species.

---

#### List Families

```
GET /forest/family-specie/
```

**Auth:** Bearer Token

**Query Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `page` | integer | Page number |

**Response `200 OK`:**

```json
{
  "count": 54,
  "next": "https://geogis.uner.gy/forest/family-specie/?page=3",
  "previous": "https://geogis.uner.gy/forest/family-specie/",
  "results": [
    { "id": 11, "name": "Myrtaceae" },
    { "id": 12, "name": "Bignoniaceae" }
  ]
}
```

---

### Species

Tree and plant species catalogue with taxonomic and conservation data.

---

#### List Species

```
GET /forest/specie/
```

**Auth:** Bearer Token

**Query Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `page` | integer | Page number |
| `page_size` | integer | Items per page |
| `scientific_name` | string | Filter by scientific name |
| `common_name` | string | Filter by common/vernacular name |

**Response `200 OK`:**

```json
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    {
      "scientific": "Cedrela odorata",
      "common": "Cedro",
      "division": "Magnoliophyta",
      "clase": "Magnoliopsida",
      "order": "Sapindales",
      "gender": "Cedrela",
      "cites": "Apéndice III",
      "uicn": "Vulnerable (VU)",
      "mads": "Vulnerable (VU)",
      "uso": "Actividades productivas",
      "distribution": "Restringida",
      "family": 1,
      "veda": null
    }
  ]
}
```

---

#### Search by Scientific Name

```
GET /forest/specie/?scientific_name={name}&page={page}
```

**Example:**

```
GET /forest/specie/?scientific_name=Cedrela odorata&page=1
```

Returns an empty `results` array when no match is found — never a 404.

---

#### Search by Common Name

```
GET /forest/specie/?common_name={name}&page={page}
```

**Example:**

```
GET /forest/specie/?common_name=Cedro&page=1
```

---

#### Create Species

```
POST /forest/specie/
```

**Auth:** Bearer Token  
**Content-Type:** `application/json`

**Request Body:**

```json
{
  "scientific": "Cedrela odorata",
  "common": "Cedro",
  "division": "Magnoliophyta",
  "clase": "Magnoliopsida",
  "order": "Sapindales",
  "gender": "Cedrela",
  "cites": "Apéndice III",
  "uicn": "Vulnerable (VU)",
  "mads": "Vulnerable (VU)",
  "uso": "Actividades productivas",
  "distribution": "Restringida",
  "family": 1,
  "veda": null
}
```

**Response `201 Created`:** The created species object.

**Response `400 Bad Request`:** When the scientific name already exists.

```json
{
  "scientific": ["specie with this Nombre científico already exists."]
}
```

---

#### Update Species (Full)

```
PUT /forest/specie/{scientific}/
```

**Auth:** Bearer Token  
**Path Parameter:** `scientific` — URL-encoded scientific name (e.g., `Cedrela%20odorata`)

**Request Body:** Complete species object (all fields required).

**Response `200 OK`:** Updated species object.

**Response `404 Not Found`:**

```json
{
  "detail": "No Specie matches the given query."
}
```

---

#### Update Species (Partial)

```
PATCH /forest/specie/{scientific}/
```

**Auth:** Bearer Token  
**Path Parameter:** `scientific` — URL-encoded scientific name

**Request Body:** Only the fields to update.

```json
{
  "uicn": "En Peligro (EN)",
  "mads": "En Peligro (EN)"
}
```

**Response `200 OK`:** Complete updated species object.

---

### Protected Species (Vedas)

Species under national or international prohibition/protection orders.

---

#### List Protected Species

```
GET /forest/prohibited-specie/
```

**Auth:** Bearer Token

**Response `200 OK`:**

```json
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    {
      "scientific": "Swietenia macrophylla",
      "synonymous": "Swietenia macrophylla King",
      "category": "VU",
      "level": "NAC",
      "entity": "MADS",
      "validity": "IND"
    },
    {
      "scientific": "Cedrela odorata",
      "synonymous": null,
      "category": "VU",
      "level": "NAC",
      "entity": "INDERENA",
      "validity": "IND"
    }
  ]
}
```

---

### Shapefiles

Async endpoints for downloading geographic layer files. All shapefile endpoints use **API Key** authentication.

The download flow is asynchronous:
1. POST to initiate — receive a `task_id`
2. GET the task status until it completes
3. Download the resulting file

---

#### Request Shapefile Download

```
POST /forest/shapes/
```

**Auth:** `X-API-Key` header  
**Content-Type:** `application/json`

**Request Body:**

```json
{
  "layer": "ecosystem"
}
```

**Response:** Task object containing a UUID `task_id`.

---

#### Request Shapefile Download by Layer

```
POST /forest/shapes/{layer}/
```

**Auth:** `X-API-Key` header  
**Path Parameter:** `layer` — layer name (e.g., `ecosystem`)

---

#### Check Download Task Status

```
GET /forest/shapes/{task_id}/
```

**Auth:** `X-API-Key` header  
**Path Parameter:** `task_id` — UUID from the download response

**Example:**

```
GET /forest/shapes/ae3642e0-4932-4a15-b023-118456747d97/
```

Poll this endpoint until the task status indicates completion.

---

## Data Models

### Species

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `scientific` | string | Yes | Scientific (Latin) name — must be unique |
| `common` | string | Yes | Common or vernacular name |
| `division` | string | No | Plant division (e.g., `Magnoliophyta`) |
| `clase` | string | No | Plant class (e.g., `Magnoliopsida`) |
| `order` | string | No | Plant order (e.g., `Sapindales`) |
| `gender` | string | No | Genus name |
| `cites` | string | No | CITES listing (e.g., `Apéndice II`, `Apéndice III`, `No aplica`) |
| `uicn` | string | No | IUCN Red List status |
| `mads` | string | No | Colombian MADS conservation status |
| `uso` | string | No | Use category (e.g., `Actividades productivas`) |
| `distribution` | string | No | Distribution type (e.g., `Restringida`, `Cosmopolita`) |
| `family` | integer | Yes | Foreign key — ID from `/forest/family-specie/` |
| `veda` | string \| null | No | Protection order reference, or `null` if not protected |

### Protected Species (Veda)

| Field | Type | Description |
|-------|------|-------------|
| `scientific` | string | Scientific name |
| `synonymous` | string \| null | Accepted synonyms |
| `category` | string | Conservation category (`VU`, `EN`, `CR`, …) |
| `level` | string | Scope: `NAC` (national), `INT` (international) |
| `entity` | string | Issuing authority (`MADS`, `INDERENA`, …) |
| `validity` | string | `IND` = indefinite |

### Family

| Field | Type | Description |
|-------|------|-------------|
| `id` | integer | Unique identifier |
| `name` | string | Family name (e.g., `Myrtaceae`) |

---

## Error Reference

| Status | Meaning |
|--------|---------|
| `400 Bad Request` | Invalid input or duplicate unique field |
| `401 Unauthorized` | Missing or invalid JWT / API Key |
| `404 Not Found` | Resource does not exist |

All error responses include a JSON body with descriptive messages.
