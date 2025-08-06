# **Technical Design Document: Jewelry Ecommerce Store**

**Version:** 1.0
**Date:** [Current Date]
**Author:** Technical Architect

## 1. Introduction

### 1.1. Overview

This document outlines the technical architecture, design, and implementation guidelines for the **Jewelry Ecommerce Store**. The project is a web application built on the Django framework, providing a platform for customers to browse, purchase, and manage orders for jewelry. This document serves as a blueprint for the development team to ensure the final product is manageable, scalable, secure, and maintainable.

### 1.2. Goals & Objectives

- **Functionality:** Deliver all features specified in the project overview, including user management, product catalog, shopping cart, payments, and order tracking.
- **Scalability:** Design an architecture that can handle growth in traffic, products, and users.
- **Security:** Implement industry-standard security practices to protect user data and financial transactions.
- **Maintainability:** Create a well-structured and documented codebase that is easy to understand and extend.
- **Performance:** Ensure fast page load times and responsive user interactions.

## 2. System Architecture

We will adopt a layered, service-oriented architecture. This decouples different parts of the system, making it easier to scale and maintain.

### 2.1. High-Level Architecture Diagram

```
+----------------+      +----------------+      +-----------------+      +-----------------+
|   User/Client  | <--> |   Web Server   | <--> |  App Server     | <--> |   Django App    |
| (Browser/Mobile) |      |    (Nginx)     |      |  (Gunicorn)     |      | (Business Logic)  |
+----------------+      +----------------+      +-----------------+      +--------+--------+
                                                                                  |
                                    +---------------------------------------------+---------------------------------------------+
                                    |                                             |                                             |
                          +---------v---------+                         +---------v---------+                         +---------v---------+
                          |     Database      |                         |      Cache        |                         |     Task Queue    |
                          |   (PostgreSQL)    |                         |      (Redis)      |                         | (Celery & Redis)  |
                          +-------------------+                         +-------------------+                         +-------------------+
                                    |                                                                                       |
                                    |                                                                                       |
                          +---------v---------+                                                                     +---------v---------+
                          |   File Storage    |                                                                     | 3rd Party APIs  |
                          | (AWS S3 / Local)  |                                                                     | (Stripe, etc.)  |
                          +-------------------+                                                                     +-------------------+
```

### 2.2. Component Breakdown

- **Web Server (Nginx):** The entry point for all HTTP requests. It is responsible for serving static files (CSS, JS, images), load balancing (if multiple app servers are used), and acting as a reverse proxy to the application server.
- **Application Server (Gunicorn):** A WSGI server that runs the Django application. It manages worker processes to handle concurrent requests, translating HTTP requests into a format Django can understand.
- **Django Application:** The core of the system containing all business logic, data models, APIs, and templates.
- **Database (PostgreSQL):** The primary data store for all persistent data like users, products, orders, etc. PostgreSQL is chosen for its robustness, reliability, and advanced features like full-text search and JSONB fields.
- **Cache (Redis):** An in-memory data store used for caching frequently accessed data (e.g., product lists, categories) to reduce database load and improve response times.
- **Task Queue (Celery with Redis as a broker):** Used for offloading long-running or asynchronous tasks from the main request-response cycle. Examples include sending confirmation emails, processing images, or generating reports.
- **File Storage (AWS S3 or similar):** For storing user-uploaded media files like product images. Using a service like S3 decouples file storage from the application server, which is crucial for scalability and stateless deployments. For local development, Django's local file storage can be used.
- **Third-Party APIs:** External services like **Stripe** for payment processing.

## 3. Technology Stack

| Component                | Technology                                                                       | Justification                                                                                               |
| ------------------------ | -------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| **Backend Framework**    | **Django 4.x**                                                                   | Robust, secure, and includes a powerful ORM and admin panel ("batteries-included"). Perfect for e-commerce. |
| **API Framework**        | **Django Rest Framework (DRF)**                                                  | The industry standard for building powerful and flexible REST APIs with Django.                             |
| **Database**             | **PostgreSQL 14+**                                                               | Production-grade relational database with excellent performance, scalability, and feature set.              |
| **Asynchronous Tasks**   | **Celery 5.x**                                                                   | Distributed task queue for handling background processes reliably.                                          |
| **Message Broker/Cache** | **Redis 7.x**                                                                    | High-performance in-memory store, serving as both the Celery message broker and the Django cache backend.   |
| **Frontend Framework**   | **Bootstrap 5 or Tailwind CSS**                                                  | Provides a solid foundation for building a responsive, mobile-first UI quickly.                             |
| **Payment Gateway**      | **Stripe** (via `stripe-python` library)                                         | Excellent developer experience, secure, and widely adopted.                                                 |
| **Image Handling**       | **Pillow**                                                                       | The de-facto Python library for image processing, required by Django's `ImageField`.                        |
| **Testing**              | **pytest-django**                                                                | A powerful and Pythonic testing framework that simplifies writing tests for Django projects.                |
| **Environment Mgmt**     | **python-dotenv**                                                                | For managing environment variables, keeping secrets out of source code.                                     |
| **Deployment**           | **Gunicorn** (App Server), **Nginx** (Web Server), **Docker** (Containerization) | A standard, robust, and scalable stack for deploying Django applications.                                   |

## 4. Application & Data Model Design

The project will be organized into logical Django apps to promote modularity and separation of concerns.

### 4.1. Core Django Apps

- `users`: Manages user accounts, profiles, and authentication.
- `products`: Manages products, categories, collections, and product reviews.
- `orders`: Manages the entire order lifecycle, from creation to fulfillment.
- `cart`: Manages the shopping cart functionality.
- `core`: Contains base models, utilities, management commands, and configurations shared across the project.

### 4.2. Data Models (`models.py`)

#### **`users.models.User`**

We will extend Django's built-in `AbstractUser` to add custom fields.

```python
# users/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    # Default fields (username, password, email, first_name, last_name) are inherited
    email = models.EmailField(unique=True) # Make email the unique identifier

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    shipping_address = models.TextField(blank=True, null=True)
    billing_address = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.user.username
```

#### **`products` App Models**

```python
# products/models.py
from django.db import models
from django.conf import settings

class Category(models.Model):
    name = models.CharField(max_length=255, unique=True)
    slug = models.SlugField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = 'Categories'

    def __str__(self):
        return self.name

class Product(models.Model):
    category = models.ForeignKey(Category, related_name='products', on_delete=models.SET_NULL, null=True)
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    sku = models.CharField(max_length=100, unique=True, help_text="Stock Keeping Unit")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

class ProductImage(models.Model):
    product = models.ForeignKey(Product, related_name='images', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='products/')
    alt_text = models.CharField(max_length=255, blank=True)
    is_featured = models.BooleanField(default=False)

    def __str__(self):
        return f"Image for {self.product.name}"

class Review(models.Model):
    product = models.ForeignKey(Product, related_name='reviews', on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    rating = models.PositiveIntegerField(choices=[(i, i) for i in range(1, 6)])
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('product', 'user') # One review per user per product
```

#### **`cart` and `orders` App Models**

```python
# orders/models.py
from django.db import models
from django.conf import settings

class Order(models.Model):
    class OrderStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        PROCESSING = 'PROCESSING', 'Processing'
        SHIPPED = 'SHIPPED', 'Shipped'
        DELIVERED = 'DELIVERED', 'Delivered'
        CANCELLED = 'CANCELLED', 'Cancelled'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    order_id = models.CharField(max_length=120, unique=True)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=OrderStatus.choices, default=OrderStatus.PENDING)
    shipping_address = models.TextField()
    billing_address = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    # Payment details
    stripe_payment_intent_id = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return self.order_id

class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey('products.Product', on_delete=models.PROTECT) # Protect product from deletion if in an order
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2) # Price at time of purchase

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"
```

_Note on `cart`:_ The shopping cart will be primarily session-based for guest users. When a user logs in, their session cart will be merged with a database-persisted cart if one exists. For simplicity, a database model for the cart is omitted here, but could be implemented as a `Cart` and `CartItem` model similar to `Order` and `OrderItem` for persistent storage for logged-in users.

## 5. API Design (Django Rest Framework)

A RESTful API will be provided for potential use by a JavaScript frontend (e.g., React, Vue) or a mobile application.

- **Authentication:** JWT (JSON Web Token) will be used for stateless API authentication. `djangorestframework-simplejwt` is a good choice.
- **Base URL:** `/api/v1/`

### 5.1. Key Endpoints

| Endpoint                                | Method   | Description                                                 | Authentication |
| --------------------------------------- | -------- | ----------------------------------------------------------- | -------------- |
| `/api/v1/users/register/`               | POST     | Register a new user.                                        | None           |
| `/api/v1/users/token/`                  | POST     | Obtain JWT token pair (access, refresh).                    | None           |
| `/api/v1/users/token/refresh/`          | POST     | Refresh an access token.                                    | None           |
| `/api/v1/users/me/`                     | GET/PUT  | Get or update the current user's profile.                   | Required       |
| `/api/v1/products/`                     | GET      | List all products (with filtering/searching).               | Optional       |
| `/api/v1/products/{slug}/`              | GET      | Retrieve a single product by its slug.                      | Optional       |
| `/api/v1/categories/`                   | GET      | List all product categories.                                | Optional       |
| `/api/v1/cart/`                         | GET      | Get the current user's shopping cart.                       | Required       |
| `/api/v1/cart/add/`                     | POST     | Add an item to the cart. `{"product_id": 1, "quantity": 1}` | Required       |
| `/api/v1/cart/update/`                  | PUT      | Update an item's quantity in the cart.                      | Required       |
| `/api/v1/cart/remove/`                  | DELETE   | Remove an item from the cart.                               | Required       |
| `/api/v1/orders/`                       | GET/POST | List user's orders or create a new one.                     | Required       |
| `/api/v1/orders/{order_id}/`            | GET      | Retrieve a specific order.                                  | Required       |
| `/api/v1/orders/create-payment-intent/` | POST     | Create a Stripe Payment Intent.                             | Required       |

## 6. Detailed Feature Implementation Plan

### 6.1. Payment Gateway Integration (Stripe)

This is a critical, security-sensitive feature. The flow will be:

1.  **Frontend:** User clicks "Checkout". The frontend sends the cart contents to the backend.
2.  **Backend:** The backend calculates the total amount and creates a **Stripe Payment Intent** using the `stripe-python` library. This intent represents the user's attempt to pay.
3.  **Backend:** The server returns the `client_secret` of the Payment Intent to the frontend. **Never send the full Payment Intent object or your secret API key to the frontend.**
4.  **Frontend:** Use the `client_secret` with Stripe.js to securely collect payment details (credit card info) via Stripe's embedded form elements. The card details never touch your server.
5.  **Frontend:** Stripe.js processes the payment and returns a success or failure status.
6.  **Backend (Webhook):** Set up a dedicated webhook endpoint in your Django application to listen for events from Stripe (e.g., `payment_intent.succeeded`). This is crucial for fulfillment. When a successful payment event is received:
    - Verify the webhook signature to ensure it's from Stripe.
    - Retrieve the Payment Intent from the event payload.
    - Update the `Order` status in your database to 'Processing'.
    - Decrement product stock.
    - Trigger an asynchronous task (Celery) to send a confirmation email to the user.

### 6.2. Admin Dashboard

Leverage Django's built-in admin. Customize it extensively for usability:

- In `admin.py` for each app, register the models.
- Use `list_display` to show important fields in the model list view.
- Use `list_filter` for easy filtering (e.g., by category, by order status).
- Use `search_fields` to enable searching (e.g., search orders by user email, search products by name or SKU).
- Use `inlines` to manage related models on the same page (e.g., manage `ProductImage`s from the `Product` admin page).

## 7. Project Structure (File Layout)

```
jewelry_store/
├── .env                # Environment variables (DO NOT COMMIT)
├── .gitignore
├── manage.py
├── requirements.txt
├── jewelry_store/      # Main project configuration
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py     # Project settings
│   ├── urls.py         # Project-level URL routing
│   └── wsgi.py
├── apps/               # Directory for all custom apps
│   ├── core/
│   ├── users/
│   │   ├── migrations/
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── tests.py
│   │   ├── urls.py
│   │   └── views.py
│   ├── products/
│   │   └── ... (similar structure)
│   ├── cart/
│   │   └── ... (similar structure)
│   └── orders/
│       └── ... (similar structure)
├── static/             # Project-wide static files (CSS, JS)
│   ├── css/
│   └── js/
└── templates/          # Project-wide templates
    ├── base.html
    └── ...
```

## 8. Development & Deployment Guidelines

### 8.1. Environment Setup

- Use `venv` for virtual environment isolation: `python -m venv venv`.
- Store all dependencies in `requirements.txt`.
- Store all sensitive keys and environment-specific settings (e.g., `DEBUG`, `DATABASE_URL`, `STRIPE_SECRET_KEY`) in a `.env` file. Use `python-dotenv` to load these into the environment. The `.env` file must be in `.gitignore`.

### 8.2. Coding Standards

- **PEP 8:** All Python code must adhere to the PEP 8 style guide. Use a linter like `flake8` or `black` to enforce this.
- **Docstrings:** All modules, classes, and functions should have clear, concise docstrings.
- **Naming Conventions:** Follow Django's standard naming conventions (e.g., singular model names, plural app names in URLs).

### 8.3. Testing Strategy

- Use `pytest` and `pytest-django`.
- **Unit Tests:** Test individual functions and model methods in isolation.
- **Integration Tests:** Test the interaction between different components (e.g., does calling a view correctly update a model?).
- **API Tests:** Use DRF's `APIClient` to test API endpoints, checking for correct status codes, authentication, and response data.
- Aim for a high test coverage, especially for critical business logic like payments and order processing.

### 8.4. Security Best Practices

- **Environment Variables:** **Never** hardcode secrets in the code.
- **HTTPS:** Enforce HTTPS in production using Nginx.
- **Django Security:** Keep Django's built-in security middleware enabled (`CsrfViewMiddleware`, `SecurityMiddleware`, etc.).
- **SQL Injection:** Use the Django ORM to prevent SQL injection. Avoid raw SQL queries wherever possible.
- **Cross-Site Scripting (XSS):** Use Django's template engine, which auto-escapes variables. Be cautious when using the `|safe` filter.
- **Password Hashing:** Django's default password hashing is secure; do not change it.
- **Webhook Security:** Always verify the signature of incoming webhooks (e.g., from Stripe) to prevent forgery.

### 8.5. Scalability Considerations

- **Stateless Application:** The Django app should be stateless. Store session data in Redis/cache and user-uploaded files in S3. This allows you to run multiple instances of the application server behind a load balancer.
- **Database Optimization:**
  - Use `select_related` and `prefetch_related` to optimize database queries and avoid the N+1 problem.
  - Add database indexes (`db_index=True`) to fields that are frequently used in `filter()`, `exclude()`, and `order_by()` clauses (e.g., slugs, foreign keys).
- **Caching:** Aggressively cache data that doesn't change often. Cache entire rendered pages for anonymous users, API responses, or complex query results.
- **Asynchronous Tasks:** Use Celery for any task that might take more than a few hundred milliseconds to ensure the web server can respond to requests quickly.

### 8.6. Deployment

- **Containerization:** Use **Docker** and **Docker Compose** to create a reproducible environment for development and production. This simplifies setup and deployment.
- **Production Stack:**
  - **Database:** A managed PostgreSQL service (e.g., AWS RDS, Heroku Postgres).
  - **Web Server:** Nginx.
  - **App Server:** Gunicorn.
  - **CI/CD:** Implement a CI/CD pipeline (e.g., using GitHub Actions, GitLab CI) to automate testing and deployment.

---
