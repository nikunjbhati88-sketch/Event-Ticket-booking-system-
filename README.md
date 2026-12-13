# Incubyte Event Ticket Booking System

A full-stack implementation using React, Tailwind CSS, FastAPI and MongoDB.

## Features included
- React event discovery page with green responsive theme, search and category filters.
- FastAPI REST API.
- MongoDB collections for users, events and bookings.
- Registration and login with bcrypt password hashing and JWT.
- Admin-only event create/update/delete and add-seats endpoints.
- User booking list, ticket booking and cancellation.
- Atomic seat updates for booking and cancellation.
- Pytest starter test for the health endpoint.

## Requirements
- Python 3.12+
- MongoDB
- Node.js LTS
- Git

## Setup

### 1. Database
Start MongoDB locally. The API creates indexes at startup.

### 2. Backend
```bash
cd backend
copy .env.example .env
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
Set your MongoDB URL and a long random JWT secret in `.env`.

Then:
```bash
pytest
uvicorn app.main:app --reload
```
API runs at `http://localhost:8000`. Health endpoint: `GET http://localhost:8000/api/health`.

### 3. Create an admin account
Register a normal account using `/api/auth/register`, then promote it in MongoDB Compass or the shell:
```javascript
db.users.updateOne(
  { email: "your-email@example.com" },
  { $set: { role: "admin" } }
);
```
Never expose admin registration publicly.

### 4. Frontend
Open a second terminal:
```bash
cd frontend
npm install
npm run dev
```
Open the Vite URL shown in the terminal, usually `http://localhost:5173`.

## API routes
- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/auth/me` (authenticated)
- `GET /api/events/` (supports `q`, `name`, `category`, `venue`, `from`, `to`, `minPrice`, `maxPrice`)
- `GET /api/events/{id}`
- `POST /api/events/` (ADMIN)
- `PUT /api/events/:id` (ADMIN)
- `DELETE /api/events/:id` (ADMIN)
- `POST /api/events/:id/seats` (ADMIN)
- `POST /api/events/:id/book` (authenticated; body `{ "tickets": 2 }`)
- `POST /api/bookings/` (authenticated; body `{ "event_id": "...", "tickets": 2 }`)
- `GET /api/bookings/my` (authenticated)
- `POST /api/bookings/:id/cancel` (authenticated owner only)

## Important notes
- Booking stores the ticket price at booking time in `total_price`.
- Booking reserves seats atomically; failed booking writes restore reserved seats.
- Cancellation uses a conditional status update to prevent double-canceling and restores seats.
- Event code uniqueness is enforced by a database unique constraint.
- Event time and price are validated by the backend.
- For production, configure HTTPS, strict CORS, rate limiting, secure secret management, logging, database backups and stronger request validation.
- The frontend includes event discovery, registration/login, booking/cancellation, booking history and admin event creation.

## TDD
The project includes health and schema validation tests. Add database-backed tests for duplicate event codes, sold-out events, ownership checks, cancellation timing and concurrent bookings before submitting.

## AI usage
Use AI tools transparently. Keep exact, unedited exports of all AI conversations used for this assessment in `prompts/`, as required by the assessment. Do not substitute summaries for original exports. Add the AI co-author trailer to commits where AI contributed, following the assessment instructions. Review, understand and manually verify all generated code before submission.
