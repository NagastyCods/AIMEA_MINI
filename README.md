# AIMEA Mini

AI-powered medical emergency assistant: chat, SOS logging, hospital search (OpenStreetMap), user accounts, and an admin dashboard.

## Requirements

- Node.js 18+
- MongoDB (local or [MongoDB Atlas](https://www.mongodb.com/atlas))

## Setup

1. Copy environment template and edit values:

   ```bash
   cp .env.example .env
   ```

2. Install dependencies:

   ```bash
   npm install
   ```

3. Start the server:

   ```bash
   npm start
   ```

4. Open [http://localhost:3000](http://localhost:3000)

## Environment variables

See `.env.example` for the full list. Important keys:

| Variable | Purpose |
|----------|---------|
| `MONGODB_URI` | MongoDB connection string |
| `OPENAI_API_KEY` | Enables full AI chat and vision (optional) |
| `ADMIN_PASSWORD` | Admin dashboard login (**required in production**) |

## Scripts

- `npm start` — run the web server
- `npm test` — syntax-check all project JavaScript files

## Admin

Open [http://localhost:3000/admin](http://localhost:3000/admin) (not the main home URL). Sign in with `ADMIN_PASSWORD`.

## Disclaimer

AIMEA provides guidance only. It is not a substitute for professional medical care. Call **911** (or your local emergency number) in life-threatening emergencies.
