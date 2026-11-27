
# Eves Shop API

The backend for **Eves Shop**, a dropshipping store. It is a Django REST API that handles products, customer accounts and orders. The shop front end is a separate React project.

## Screenshots

The public products API. The supplier name, link and cost are never included:

![Products API](screenshots/api-products.png)

The admin page, where the owner follows each order:

![Admin orders](screenshots/admin-orders.png)

The admin products list, with the profit on every product:

![Admin products](screenshots/admin-products.png)

## How the store works

Eves Shop sells products without keeping any stock. The store owner buys from a supplier only after a customer orders.

1. A customer adds products to their cart and places an order.
2. The order appears in the admin page with the status **New**, along with the customer's delivery details.
3. The owner opens the supplier link saved on each product, orders the item and sets the status to **Sent to supplier**.
4. When the supplier ships it, the owner adds the tracking number and sets the status to **Shipped**, then **Delivered**.
5. The customer sees every status change and the tracking number on their My Orders page.

## Features

- Product catalogue with categories, search and a category filter
- Supplier name, link and cost are kept private. They are never sent through the public API, and the admin shows the profit on every product
- Customer sign-up and login with JWT tokens
- Orders are priced on the server. The browser only sends product ids and quantities, so a customer cannot change a price
- Each order line copies the product name, price and supplier cost when the order is placed, so old orders do not change if a product is edited later
- Order statuses: New, Sent to supplier, Shipped, Delivered and Cancelled, plus a tracking number
- A customer can only see their own orders
- Admin page for managing products, categories and orders

## Tech stack

- Python and Django
- Django REST framework
- Simple JWT for login tokens
- django-cors-headers
- Pillow for product images
- SQLite while developing on a computer

## API endpoints

| Method | URL | Who can use it | What it does |
| --- | --- | --- | --- |
| POST | `/api/auth/register/` | Anyone | Creates a customer account |
| POST | `/api/auth/login/` | Anyone | Returns `access` and `refresh` tokens |
| POST | `/api/auth/refresh/` | Anyone with a refresh token | Returns a new `access` token |
| GET | `/api/auth/me/` | Logged in | Shows who is logged in |
| GET | `/api/products/` | Anyone | Lists available products. Optional: `?category=slug` and `?search=text` |
| GET | `/api/products/categories/` | Anyone | Lists categories |
| GET | `/api/products/<slug>/` | Anyone | Shows one product |
| GET | `/api/orders/` | Logged in | Lists my orders |
| POST | `/api/orders/` | Logged in | Places an order |
| GET | `/api/orders/<id>/` | Logged in | Shows one of my orders |

Example request to place an order:

```json
{
  "full_name": "Ada Obi",
  "phone": "08012345678",
  "address": "12 Marina Road",
  "city": "Lagos Island",
  "state": "Lagos",
  "items": [
    { "product": 1, "quantity": 2 }
  ]
}
```

## Run it on your computer

```bash
git clone https://github.com/eve-beep-ij/eves-shop-api.git
cd eves-shop-api
python3 -m venv env
source env/bin/activate
pip install -r requirements.txt
```

Create a file called `.env` in the main folder with these two lines. Make your own secret key and keep it private:

```
SECRET_KEY=your-own-long-random-secret-key
DEBUG=True
```

Then set up the database and start the server:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The API runs at `http://127.0.0.1:8000/api/` and the admin page at `http://127.0.0.1:8000/admin/`. Add a category and a product in the admin before you try the shop.

## Settings you can change with environment variables

| Variable | What it does |
| --- | --- |
| `SECRET_KEY` | Required. Django's secret key |
| `DEBUG` | `True` while developing. Leave it out online |
| `ALLOWED_HOSTS` | Comma separated list of website addresses this server answers to |
| `CSRF_TRUSTED_ORIGINS` | Comma separated list of trusted addresses, including `https://` |
| `CORS_ALLOWED_ORIGINS` | Comma separated list of front end addresses allowed to call the API |
| `MEDIA_ROOT` | Folder where product images are saved |

## Project structure

```
core/       Project settings and main URLs
accounts/   Sign-up, login and "who is logged in"
products/   Categories and products
orders/     Orders, order items and statuses
```

## Status

The shop works from start to finish on a local computer. Still to do:

- Online payment with Paystack
- Deployment

## Front end

The React front end lives in its own repository (link added once it is pushed).