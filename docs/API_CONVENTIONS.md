
# API Conventions

## Base URL

All application endpoints are versioned under:

`/api/v1`

## Resource naming

- Use plural nouns for collections.
- Use lowercase kebab-case for multiword URL segments.
- Use UUIDs for externally exposed resource identifiers.
- Use JSON for request and response bodies unless documented otherwise.

Examples:

- `GET /api/v1/customers`
- `POST /api/v1/customers`
- `GET /api/v1/customers/{customer_id}`
- `PATCH /api/v1/customers/{customer_id}`
- `DELETE /api/v1/customers/{customer_id}`

## HTTP methods

| Method | Purpose |
|---|---|
| GET | Retrieve resources |
| POST | Create resources or execute business actions |
| PATCH | Partially update resources |
| DELETE | Delete or archive resources when authorized |

## HTTP status codes

| Status | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 202 | Accepted for asynchronous processing |
| 204 | Successful operation without response body |
| 400 | Invalid request |
| 401 | Authentication required |
| 403 | Permission denied |
| 404 | Resource not found or intentionally concealed |
| 409 | State, uniqueness, or concurrency conflict |
| 422 | Request validation failure |
| 429 | Rate limit exceeded |
| 500 | Unexpected server error |
| 503 | Service temporarily unavailable |

## Error response contract

All application errors must follow this structure:

```json
{
  "error": {
    "code": "validation_error",
    "message": "The request contains invalid data.",
    "details": {
      "fields": []
    }
  }
}
```

`error.code` is stable and must not be translated.

`error.message` may be localized.

The API uses the `Accept-Language` header to select a supported language.

Supported languages:

- `en`
- `es`

## Initial error codes

| Code | Meaning |
|---|---|
| internal_error | Unexpected server error |
| validation_error | Invalid request data |
| resource_not_found | Resource not found |
| authentication_required | Authentication required |
| permission_denied | Permission denied |
| resource_conflict | State or uniqueness conflict |
| service_not_ready | Dependency unavailable |
| application_error | Generic application error |

## Pagination

List endpoints will use:

- `page`: one-based page number.
- `page_size`: number of records per page.
- Maximum page size: 100.

Initial response shape:

```json
{
  "items": [],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total": 0,
    "total_pages": 0
  }
}
```

## Filtering and ordering

- Filters must be explicitly allowlisted.
- Ordering fields must be explicitly allowlisted.
- Arbitrary SQL fragments are never accepted.
- Tenant context must be applied before returning records.

## Idempotency

Critical operations may support the `Idempotency-Key` header.

The backend must define the scope, expiration, and behavior of each idempotent operation.

## Localization

The frontend owns interface translations.

The backend localizes API messages using `Accept-Language`, while preserving stable error codes.
