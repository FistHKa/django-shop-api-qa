# 🛒 Shop API — Django REST Project

## 📌 Project Overview

This project is a Django-based online course shop featuring a REST API 
and a simple server-rendered UI built with custom Django templates.

It demonstrates backend development and QA practices, including token-based
authentication, role-based access control, filtering, pagination, ordering,
automated testing, and manual API testing. 

The project is designed as a portfolio example to showcase practical backend
and QA skills, with a focus on code quality, test coverage, and a reproducible
setup using Docker and CI.

---

## 🔑 Key Features

### Backend & API
- REST API built with Django REST Framework
- Token-based authentication (DRF TokenAuth)
- Clear separation of public and protected endpoints
- Role-based access control (admin vs regular users)
- Proper HTTP status codes for authorization and validation errors
- Consistent and predictable API behavior for easier testing and client usage
- OpenAPI 3.0 schema + Swagger UI for API documentation

### Course Catalog
- Course listing grouped by categories
- Filtering, pagination, and ordering for course listings
- Predictable and consistent API responses for client-side consumption

### Business Logic
- Shopping cart with quantity validation
- Order creation with immutable order item snapshots
- Backend-enforced business rules (e.g., one review per user per course)
- Server-maintained counters for enrolled students and reviews

### Testing & Quality
- Automated API and application tests with Pytest covering multiple layers
  of the application (models, views, serializers, filters, permissions, API)
- Test coverage for authentication, permissions, filtering, pagination,
  ordering, and negative cases
- Manual API testing via Postman with documented test scenarios and screenshots
- Demo data generation for reproducible manual and automated testing

### User Interface
- Simple server-rendered UI built with custom Django templates
- Course browsing with filtering, sorting, and pagination
- Authentication-aware UI behavior (login-required actions)
- Cart and checkout flow for end-to-end interaction

### Infrastructure
- Docker and Docker Compose for reproducible local setup
- Environment-based configuration
- CI pipeline for automated test execution

---

## 🛠️ Tech Stack

**Backend**
- Python 3.x
- Django
- Django REST Framework (DRF)
- DRF Spectacular (OpenAPI / Swagger)

**Database**
- SQLite (dev / demo)

**Authentication & Authorization**
- DRF Token Authentication
- Role-based access control (admin vs regular users)

**Testing**
- Pytest
- Factory Boy (test data factories)
- Postman (manual API testing: collection + screenshots)

**Infrastructure & DevOps**
- Docker 
- Docker Compose
- GitHub Actions (CI: run tests on push / PR)

**Frontend**
- Django Templates (server-rendered UI)

**Configuration**
- Environment variables via `.env` files (`.env.example` provided)

---

## ▶️ How to Run the Project

This section describes how to run the project using Docker (recommended) or 
locally for development purposes.

---

### Prerequisites
- Docker
- Docker Compose
- Python 3.11 (for local run)
- Pipenv (for local run)

---

### Option 1: Run with Docker (recommended)

Clone the repository and start the application using Docker Compose:

```bash
docker compose up --build
```

Once the containers are up, the application will be available at:

```
http://localhost:8000
```

This option provides a fully reproducible environment for running the application and automated tests.

---

### Option 2: Run Locally (development)

Install dependencies using Pipenv, apply migrations, and start the development server:

```bash
pipenv install
pipenv shell
python manage.py migrate
python manage.py runserver
```
The application will be available at:

```
http://localhost:8000
```

---

### (Optional) Load Demo Data

To populate the database with demo data for testing and exploration:

```bash
python manage.py shell
>>> from shop.demo_data import create_demo_data
>>> create_demo_data()
```

This step creates demo users, categories, courses, and sample reviews.
It is optional but recommended for exploring the application and running manual API tests.

---

## 🧪 Testing

Quality assurance is an integral part of this project and is used to validate
both business logic and API behavior.

The project includes a comprehensive automated test suite as well as
documented manual API checks to verify the system from a client perspective.

### Automated Testing
- Automated tests are written using **Pytest**
- Tests cover multiple application layers including models, views,
  serializers, filters, permissions, and API endpoints
- Scenarios include authentication, permissions, filtering, pagination,
  ordering, and negative cases
- Test data is generated using **Factory Boy**
- Automated tests are executed locally and in CI to ensure regression safety

### Manual Testing
- Manual API testing is performed using **Postman**
- Tests focus on critical API flows and permission boundaries rather than exhaustive coverage
- Both positive and negative scenarios are covered
- Requests and responses are documented with screenshots
- Manual tests complement automated coverage and support exploratory testing

The manual test collection and screenshots are located in:

```
docs/manual_api_tests/
```

### Continuous Integration
- Automated tests are executed on every push and pull request using **GitHub Actions**
- CI ensures early detection of regressions and prevents breaking changes

---

## 📚 API Documentation

The project includes a documented REST API designed for development,
testing, and client-side integration.

### OpenAPI / Swagger

Interactive API documentation is available via Swagger UI:

- OpenAPI schema: `http://localhost:8000/api/v1/schema/`
- Swagger UI: `http://localhost:8000/api/v1/docs/`

This documentation is generated automatically using **DRF Spectacular**
and reflects the current API structure, serializers, permissions, and responses.

### API Structure

- Versioned API prefix: `/api/v1/`
- Authentication:
  - `POST /api/v1/token-auth/` - token-based authentication
- Public endpoints:
  - `/api/v1/categories/` - read-only
  - `/api/v1/courses/` - listing, filtering, pagination, ordering
- Protected endpoints:
  - `/api/v1/users/` - admin-only access

### Manual API Testing Artifacts

Manual API testing artifacts are stored in:

```
docs/manual_api_tests/
```

This directory contains the Postman collection and supporting artifacts
used for manual API validation.

The API documentation and manual tests together serve as a reference
for expected API behavior from a client perspective.

Automated API tests further validate these behaviors at the code level.

---

## 📁 Project Structure

The project follows a modular Django structure with a clear separation
of responsibilities between API, business logic, UI, testing, and documentation.

```
django_project/
│
├── .github/
│   └── workflows/          # CI configuration (GitHub Actions)
│
├── api/                    # REST API (DRF viewsets, serializers, filters, permissions)
├── shop/                   # Domain logic (courses, cart, orders, reviews) + server-rendered views
├── users/                  # User management (authentication, views, forms) 
├── templates/              # Server-rendered UI templates 
├── tests/                  # Automated tests (Pytest, Factory Boy)
├── docs/
│   └── manual_api_tests/   # Postman collection and manual API test artifacts
├── base/
│   ├── settings/           # Environment-based Django settings (base/dev/prod)
│   ├── urls.py             # Project-level URL configuration
│   ├── asgi.py
│   └── wsgi.py
├── Dockerfile
├── docker-compose.yml
├── Pipfile
├── .env.example
└── README.md
```

---

## 🧭 Project Status & Scope 

This project is considered feature-complete for its intended purpose
as a portfolio and learning project.

The primary goal of the project is to demonstrate backend development 
and QA practices, with a strong focus on testability, predictable API behavior,
business logic implementation and validation, automated testing,
and manual API validation.

The scope of the project intentionally focuses on:
- Clear and predictable API behavior
- Testability and coverage of critical business flows
- Reproducible local setup using Docker and CI
- Clean project structure and separation of concerns

The project does not aim to be a production-ready system and therefore
intentionally excludes advanced scalability, performance optimization,
or security hardening beyond standard Django practices.