# Task Scheduler Frontend

A modern React frontend for the Task Scheduler system, built with Vite, TypeScript, and Tailwind CSS.

## Features

- **Dashboard**: Overview of jobs and schedules with real-time statistics
- **Jobs Management**: Create, view, list, and cancel jobs with filtering and pagination
- **Schedules Management**: Create, edit, delete, and manage scheduled tasks
- **Real-time Updates**: Automatic polling for job status updates
- **Responsive Design**: Works on desktop and mobile devices

## Tech Stack

- **React 18**: UI library
- **TypeScript**: Type safety
- **Vite**: Fast build tool and dev server
- **React Router**: Client-side routing
- **TanStack Query (React Query)**: Data fetching and caching
- **Tailwind CSS**: Utility-first CSS framework
- **Axios**: HTTP client
- **date-fns**: Date formatting utilities
- **Lucide React**: Icon library

## Development

### Prerequisites

- Node.js 18+ and npm/yarn/pnpm

### Setup

1. Install dependencies:
```bash
npm install
```

2. Create a `.env` file (optional, defaults are provided):
```bash
cp .env.example .env
```

3. Start the development server:
```bash
npm run dev
```

The frontend will be available at http://localhost:3000

### Environment Variables

- `VITE_API_URL`: Backend API URL (default: `http://localhost:8000`)
- `VITE_API_KEY`: API key for authentication (default: `devapikey`)

### Build

```bash
npm run build
```

The production build will be in the `dist` directory.

### Preview Production Build

```bash
npm run preview
```

## Docker

The frontend can be run in Docker:

```bash
docker build -t task-scheduler-frontend ./frontend
docker run -p 3000:80 task-scheduler-frontend
```

Or use docker-compose from the root directory:

```bash
docker compose up frontend
```

## Project Structure

```
frontend/
├── src/
│   ├── components/     # Reusable components
│   ├── pages/          # Page components
│   ├── services/       # API client
│   ├── types/          # TypeScript types
│   ├── App.tsx         # Main app component
│   ├── main.tsx        # Entry point
│   └── index.css       # Global styles
├── public/             # Static assets
├── Dockerfile          # Production Docker image
├── nginx.conf          # Nginx configuration
├── package.json
├── tsconfig.json
└── vite.config.ts
```

## API Integration

The frontend communicates with the FastAPI backend at `/api/v1`:

- Jobs: `/api/v1/jobs`
- Schedules: `/api/v1/schedules`
- Health: `/api/v1/health/live`

All requests include the `X-API-Key` header for authentication.

