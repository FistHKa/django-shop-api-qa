# 📌 Manual API Testing - Postman Collection

This folder contains **manual API tests** created in Postman for the **Shop API** project.
Tests validate authentication, public endpoints, filtering, pagination, ordering, and admin-restricted routes.
The test set includes both **positive and negative scenarios**, following standard QA practices.

---

## 🎯 Test Scope

The following API areas were tested manually:
- Authentication (token-based)
- Public API endpoints
- Filtering, pagination, and ordering
- Protected endpoints (authorization required)

---

## 🚫 Out of Scope

The following testing types are not covered in this test set:
- Performance and load testing
- Security and penetration testing
- UI testing

---

## 🧭 Test Strategy

Manual testing focuses on verification of critical API flows and permission boundaries from a client perspective.
Most edge cases and regression scenarios are covered by the automated Pytest test suite.

---

## 🛠️ Tools
- Postman
- Django REST Framework (DRF) API
- Token-based authentication

---

## 📁 Folder Structure

```
manual_api_tests/
│
├── 1.1_login_valid.png
├── 1.2_login_invalid.png
├── 2.1_courses_list.png
├── 2.2_filter_by_category.png
├── 2.3_pagination.png
├── 2.4_ordering.png
├── 3.1_users_non_admin_403.png
├── 3.2_users_no_token_401.png
│
└── Shop_API_Manual_QA_Testing.postman_collection.json
```

Each screenshot corresponds to a Postman test scenario.
Screenshots demonstrate request setup and API responses.

---

## 🧪 Test Scenarios Covered

### **1. Authentication**

| ID  | Scenario                     | Expected Result |
|:---:|------------------------------|-----------------|
| 1.1 | Login with valid credentials | 200 OK + token  |
| 1.2 | Login with invalid password  | 400 Bad Request |

---

### **2. Courses - Public Endpoints**

| ID  | Scenario                   | Expected Result                 |
|:---:|----------------------------|---------------------------------|
| 2.1 | Get all courses            | 200 OK                          |
| 2.2 | Filter courses by category | Only matching category returned |
| 2.3 | Pagination (page=2)        | Returns page 2 data             |
| 2.4 | Ordering by price          | Sorted by price descending      |

---

### **3. Users - Admin-Only Endpoints**

| ID  | Scenario                             | Expected Result  |
|:---:|--------------------------------------|------------------|
| 3.1 | Non-admin tries to access users list | 403 Forbidden    |
| 3.2 | Request users list without token     | 401 Unauthorized |

---

## 📥 How to Import Postman Collection

1. Open **Postman**
2. Click **Import**
3. Select the file:

```
Shop_API_Manual_QA_Testing.postman_collection.json
```

4. The entire test set will appear under your Collections panel.

---

## ▶️ How to Reproduce All Tests

Docker is the recommended and primary way to run the project.
Local execution is provided as an alternative for development
or manual testing.

### Option 1: Run via Docker (recommended)

```bash
docker compose up --build
```

The API will be available at:

```
http://localhost:8000
```

---

### Option 2: Run locally (development)

If Docker is not used, the application can be started locally
using Pipenv:

```bash
pipenv install
pipenv shell
python manage.py migrate
python manage.py runserver
```

The API will be available at:

```
http://localhost:8000
```

---

## 📊 Prepare Demo Data (Optional)

To populate the database with demo data used in manual API tests:

```
python manage.py shell
>>> from shop.demo_data import create_demo_data
>>> create_demo_data()
```

This step creates demo users, categories, courses, and sample reviews.

---

## 🔐 How to Authorize Requests

Some endpoints require authentication via token.

Send a request:

```
POST /api/v1/token-auth/
```

With body:

```json
{
    "username": "demo_user_1",
    "password": "demo1234"
}
```

Copy the token from the response and use it in request headers:

```
Authorization: Token <your_token_here>
```

---

## ▶️ Run Manual API Tests

1. Open **Postman**
2. Import the provided Postman collection
3. Execute requests manually in the specified order

---

## 📝 Notes

- Manual testing via **Postman** complements the automated **Pytest** tests located in the `/tests` directory.
- Collection covers typical QA checks: authentication, filtering, permissions, pagination, ordering.
- All tests use demo users created via `create_demo_data()` and ensure **reproducible test results**.
- Tests include both **positive** and **negative** cases (200, 400, 401, 403).
- Authentication uses DRF TokenAuth.
- Tokens must be updated per session.
- Screenshots serve as visual confirmation of correct API behavior.

---

## ✔️ Manual API Testing Completed

This Postman collection confirms correctness of key API flows, permission handling, filtering logic, pagination, and error responses.
This document is intended for portfolio and demonstration purposes.