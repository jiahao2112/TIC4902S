# TIC4902S Backend

Backend services for the TIC4902S project. The application uses FastAPI, MongoDB, and Groq for AI generated travel plans.

## Features

- Generate travel plans from quiz input
- Register users and authenticate them
- Store users and generated plans in MongoDB

## Project structure

```text
app/
├── controllers/       # Request handling
├── core/              # Configuration, security, logging, service manager
├── db/                # Database client and index setup
├── entry_points/      # FastAPI app setup for each service
├── exception_handlers/
├── routes/            # API route definitions
├── schemas/           # Request and response models
└── services/          # Business logic and external service calls
```

## Requirements

- Python 3.13
- MongoDB
- A Groq API key for AI plan generation

## Setup

Create and activate a virtual environment:

```powershell
python -m venv env
.\env\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```
Create a .env file in the project root and configure the variables required by the application as follow:

```env
GROQ_API_KEY=your_groq_api_key
SECRET_KEY=your_secret_key
MONGODB_URL=your_mongodb_connection_string
MONGODB_DB_NAME=tic4902s
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

## Run the backend

From the project root:

```powershell
fastapi dev app/main.py
```

The service’s interactive API documentation is available at:

```text
http://127.0.0.1:8000/docs
```

## API

### Generate a travel plan

```http
POST /ai/generate
Content-Type: application/json
```

Example request:

```json
{
  "user_id": "example-user-id",
  "content": [
    {
      "country": "Singapore",
      "days": 1
    }
  ]
}
```

The response contains generated destinations. See the Pydantic schemas and `/docs` for the exact request and response formats.

### Signup

```http
POST /user/signup
Content-Type: application/json
```

Example request:

```json
{
  "email": "example@example.com",
  "password": "example1"
}
```

### Login

```http
POST /user/login
Content-Type: application/json
```

Example request:

```json
{
  "email": "example@example.com",
  "password": "example1"
}
```

### Current user profile

```http
GET /user/me
Authorization: Bearer <access_token>
```

## Tests

Run the test suite from the project root:

```powershell
python -m pytest
```

Run one test file:

```powershell
python -m pytest tests/test_ai_service.py -v
```

## Security notes

- Do not commit `.env` files, API keys, access tokens, or database credentials.
- Use a strong, private `SECRET_KEY`.
- Avoid logging passwords, access tokens, or other sensitive user data.