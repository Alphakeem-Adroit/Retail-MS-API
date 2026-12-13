# Retail Catalogue API Documentation

## Overview

The Retail Catalogue API provides a public, read-only
product catalogue for businesses that want to showcase
products without implementing a full e-commerce checkout
system.

Catalogue management is performed through the secured
Django administration interface.

## Base URL

Development:

http://127.0.0.1:8000/api/

## Authentication

Public catalogue endpoints do not require authentication.

Administrative operations require an authenticated staff
account with the appropriate Django permissions.

Public API consumers cannot create, update or delete
products and categories.

## Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /api/products/ | List products |
| GET | /api/products/{id}/ | Retrieve product by ID |
| GET | /api/products/by-slug/{slug}/ | Retrieve product by slug |
| GET | /api/categories/ | List active categories |
| GET | /api/categories/{slug}/ | Retrieve active category |

## Product Listing

GET /api/products/

Returns a paginated list of products belonging to active
categories.

### Query Parameters

| Parameter | Description | Example |
|-----------|-------------|---------|
| search | Search title, description and category name | Dell |
| category | Filter by category slug | laptops |
| min_price | Minimum inclusive price | 100000 |
| max_price | Maximum inclusive price | 500000 |
| status | Product availability | available |
| ordering | Product ordering | -price |
| page | Page number | 2 |
| page_size | Products per page | 10 |

### Supported Availability Values

- available
- sold_out

### Supported Ordering Values

- created_at
- -created_at
- price
- -price
- title
- -title

Default ordering is newest products first.

Product IDs are used as secondary ordering fields to
ensure deterministic results when primary ordering
values are identical.

### Pagination

- Default page size: 20
- Maximum page size: 100
- Invalid or nonexistent pages return HTTP 404.

### Example Request

GET /api/products/?category=laptops&status=available&ordering=-price&page_size=10

### Example Response

{
    "count": 1,
    "next": null,
    "previous": null,
    "results": [
        {
            "id": 1,
            "title": "Dell Latitude 5420",
            "slug": "dell-latitude-5420",
            "description": "Business laptop with 16GB RAM.",
            "price": "450000.00",
            "category": {
                "id": 1,
                "name": "Laptops",
                "slug": "laptops",
                "description": ""
            },
            "status": "available",
            "created_at": "2026-12-14T10:00:00Z",
            "images": []
        }
    ]
}

## Product Details

Products can be retrieved using either their numerical
ID or their unique slug.

GET /api/products/1/

GET /api/products/by-slug/dell-latitude-5420/

Product slugs are automatically generated during normal
model creation and remain unchanged when titles are edited.

Catalogue search and filtering parameters do not affect
individual product retrieval.

Products belonging to inactive categories are not
accessible through public endpoints.

## Categories

GET /api/categories/

Returns an unpaginated list of active categories.

GET /api/categories/laptops/

Returns an individual active category.

Inactive categories return HTTP 404 when requested
directly.

## Validation

The API rejects:

- Negative price filter values.
- Invalid numeric price values.
- Unsupported availability values.
- Minimum prices greater than maximum prices.
- Prices exceeding the supported decimal precision.

Unknown category filters and unmatched search terms
return empty paginated results.

## HTTP Status Codes

| Status | Description |
|--------|-------------|
| 200 | Successful request |
| 400 | Invalid filter parameters |
| 404 | Resource or page not found |
| 405 | HTTP method not allowed |
| 500 | Unexpected server error |

## Administration

The Django administration interface supports:

- Product creation and editing.
- Category creation and editing.
- Multiple product images.
- Product image previews.
- Product and category searching.
- Bulk product availability updates.
- Bulk category activation and deactivation.
- Product and image counts.
- Read-only product slugs.

## Data Integrity

The database enforces:

- Unique product slugs.
- Unique category names and slugs.
- Non-negative product prices.
- Valid product availability statuses.
- Required product-category relationships.

Categories referenced by products are protected against
deletion.

Deleting a product cascades to its associated product
image database records.

## Testing

Run the complete automated test suite:

    python manage.py test -v 2

The current suite contains 75 automated tests covering
public API behaviour, model constraints, category
visibility, slug generation, filtering, pagination,
ordering and administrative access.