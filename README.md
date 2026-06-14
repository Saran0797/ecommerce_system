# C4Scale Take-Home Assignment  
## Backend Engineer - Order Processing & Payment Simulation API

## 1. Project Overview

This project is a backend API for a simplified commerce order-processing workflow.

The system allows a customer to:

- View available products
- Place an order with one or more products
- Safely reduce inventory
- Initiate a simulated payment
- Process payment asynchronously using Celery
- Check final order and payment status

The goal of this project is not to build a full e-commerce platform.  
The focus is on backend ownership, API design, database modeling, transaction safety, idempotency, payment state handling, and asynchronous processing.

---

## 2. Tech Stack

- Python
- Django
- Django REST Framework
- PostgreSQL / SQLite for local testing
- Redis
- Celery
- drf-spectacular for Swagger/OpenAPI documentation
- Docker / Docker Compose optional

---

## 3. Features Implemented

### Product & Inventory

- Create product
- List products
- Unique SKU validation
- Product price validation
- Available stock validation
- Product active/inactive status

### Order Creation

- Create order with one or more products
- Validate product IDs
- Validate quantities
- Calculate order total amount
- Store order items
- Reduce inventory safely
- Prevent negative stock
- Use database transaction
- Use row-level locking with `select_for_update()`

### Idempotency

- Uses `Idempotency-Key` request header
- Prevents duplicate order creation
- Prevents duplicate stock reduction
- Returns existing order when same key is reused

### Payment Simulation

Supports simulated payment scenarios:

- Success
- Failure
- Timeout
- Insufficient funds

### Async Payment Processing

- Payment request creates a payment attempt
- Order moves to `PAYMENT_PROCESSING`
- Celery worker processes the payment asynchronously
- Final order/payment status is updated after processing

### Order Status Tracking

- Retrieve full order details
- Retrieve dedicated order status
- View payment attempt history

### Bonus Features

- Health check endpoint
- Redis product listing cache
- Cache invalidation after product creation
- Cache invalidation after order creation

---

## 4. Order Lifecycle

Order statuses:

| Status | Meaning |
|---|---|
| PENDING_PAYMENT | Order created and waiting for payment |
| PAYMENT_PROCESSING | Payment is being processed |
| PAID | Payment completed successfully |
| PAYMENT_FAILED | Payment failed, timed out, or insufficient funds |
| CANCELLED | Order was cancelled |
| EXPIRED | Order expired before payment |

Allowed transitions:

| Current Status | Allowed Next Status |
|---|---|
| PENDING_PAYMENT | PAYMENT_PROCESSING, CANCELLED, EXPIRED |
| PAYMENT_PROCESSING | PAID, PAYMENT_FAILED |
| PAYMENT_FAILED | PAYMENT_PROCESSING, CANCELLED |
| PAID | Terminal state |
| CANCELLED | Terminal state |
| EXPIRED | Terminal state |

Rules:

- Paid orders cannot be paid again.
- Cancelled orders cannot be paid.
- Expired orders cannot be paid.
- Failed payments can be retried.
- Payment attempts are stored separately for history.

---

## 5. Database Design

### Product

Stores product catalog and inventory.

Fields:

- name
- sku
- price
- available_stock
- is_active
- created_at
- updated_at

### Order

Stores order summary.

Fields:

- order_number
- customer_name
- customer_email
- status
- total_amount
- idempotency_key
- created_at
- updated_at

### OrderItem

Stores products inside an order.

Fields:

- order
- product
- quantity
- unit_price
- line_total
- created_at
- updated_at

### PaymentAttempt

Stores every payment request.

Fields:

- order
- amount
- status
- simulation_type
- payment_method
- failure_reason
- created_at
- updated_at

---

## 6. Important Engineering Decisions

### Inventory Safety

Order creation runs inside a database transaction.

Product rows are locked using:

```python
Product.objects.select_for_update()

## API Routes

Base URL for local development:

```text
http://localhost:8000
```

---

### Product APIs

Product URLs are registered under:

```python
path("api/products/", include("products.urls"))
```

Inside `products/urls.py`:

```python
urlpatterns = [
    path("", ProductListCreateAPIView.as_view(), name="product-list-create"),
]
```

Final product endpoints:

| Method | Endpoint         | Description          |
| ------ | ---------------- | -------------------- |
| GET    | `/api/products/` | List all products    |
| POST   | `/api/products/` | Create a new product |

Example:

```http
GET http://localhost:8000/api/products/
```

```http
POST http://localhost:8000/api/products/
```

---

### Order APIs

Order URLs are registered under:

```python
path("api/orders/", include("orders.urls"))
```

Inside `orders/urls.py`:

```python
urlpatterns = [
    path("", OrderCreateAPIView.as_view(), name="order-create"),
    path("<int:pk>/", OrderDetailAPIView.as_view(), name="order-detail"),
    path("<int:pk>/status/", OrderStatusAPIView.as_view(), name="order-status"),
]
```

Final order endpoints:

| Method | Endpoint                   | Description                  |
| ------ | -------------------------- | ---------------------------- |
| POST   | `/api/orders/`             | Create a new order           |
| GET    | `/api/orders/{id}/`        | Get full order details       |
| GET    | `/api/orders/{id}/status/` | Get order and payment status |

Example:

```http
POST http://localhost:8000/api/orders/
```

```http
GET http://localhost:8000/api/orders/1/
```

```http
GET http://localhost:8000/api/orders/1/status/
```

Required header for order creation:

```http
Idempotency-Key: unique-order-key-001
```

---

### Payment APIs

Payment URLs are registered under:

```python
path("api/payments/", include("payments.urls"))
```

Inside `payments/urls.py`:

```python
urlpatterns = [
    path("initiate/", PaymentInitiateAPIView.as_view(), name="payment-initiate"),
]
```

Final payment endpoint:

| Method | Endpoint                  | Description                             |
| ------ | ------------------------- | --------------------------------------- |
| POST   | `/api/payments/initiate/` | Initiate simulated payment for an order |

Example:

```http
POST http://localhost:8000/api/payments/initiate/
```

---

### Health Check API

| Method | Endpoint       | Description                                   |
| ------ | -------------- | --------------------------------------------- |
| GET    | `/api/health/` | Check application, database, and cache health |

Example:

```http
GET http://localhost:8000/api/health/
```

---

### API Documentation URLs

| Method | Endpoint       | Description              |
| ------ | -------------- | ------------------------ |
| GET    | `/api/docs/`   | Swagger UI documentation |
| GET    | `/api/schema/` | OpenAPI schema           |

Example:

```http
GET http://localhost:8000/api/docs/
```

```http
GET http://localhost:8000/api/schema/
```

---

### Admin URL

| Method | Endpoint  | Description        |
| ------ | --------- | ------------------ |
| GET    | `/admin/` | Django admin panel |

Example:

```http
GET http://localhost:8000/admin/
```

---

## Complete API Endpoint Summary

| Module   | Method | URL                        | Purpose                       |
| -------- | ------ | -------------------------- | ----------------------------- |
| Products | GET    | `/api/products/`           | List products                 |
| Products | POST   | `/api/products/`           | Create product                |
| Orders   | POST   | `/api/orders/`             | Create order                  |
| Orders   | GET    | `/api/orders/{id}/`        | Retrieve order details        |
| Orders   | GET    | `/api/orders/{id}/status/` | Retrieve order/payment status |
| Payments | POST   | `/api/payments/initiate/`  | Start simulated payment       |
| Common   | GET    | `/api/health/`             | Health check                  |
| Docs     | GET    | `/api/docs/`               | Swagger documentation         |
| Docs     | GET    | `/api/schema/`             | OpenAPI schema                |
| Admin    | GET    | `/admin/`                  | Django admin                  |

## Run Test Cases

To run all test cases, use:
```bash
python manage.py test tests
```

# Setup (Docker Recommended)

## Prerequisites

- Docker
- Docker Compose

## Follow these steps to run application on docker

Copy and edit:

```bash

# 1) Start in detached mode
docker compose up --build -d

# 2) Run migrations
docker compose exec web python manage.py migrate

# 3) (Optional) Create admin user
docker compose exec web python manage.py createsuperuser
```

## Setup (Local Without Docker)

### Prerequisites

- Python 3.12
- PostgreSQL running locally
- Redis running locally

### Create virtual environment + install dependencies

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt

python manage.py migrate
# Terminal 1
python manage.py runserver

# Terminal 2
celery -A ecommerce_system worker -l INFO   # (Windows sometimes needs: -P solo)

```