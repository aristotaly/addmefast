# ShopAssist Autopilot - Deployment Guide

This guide covers deploying ShopAssist Autopilot to production.

## Architecture Overview

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│     Vercel      │     │   Fly.io /      │     │    Supabase     │
│   (Frontend)    │────▶│   Railway       │────▶│   PostgreSQL    │
│                 │     │   (Backend)     │     │   + pgvector    │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                               │
                               ▼
                        ┌─────────────────┐
                        │    Upstash      │
                        │     Redis       │
                        └─────────────────┘
```

## Prerequisites

- GitHub account (for deployments)
- Vercel account (frontend hosting)
- Fly.io or Railway account (backend hosting)
- Supabase account (PostgreSQL with pgvector)
- Upstash account (Redis)

## Step 1: Database Setup (Supabase)

1. Create a new Supabase project at https://supabase.com

2. Enable the pgvector extension:
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   ```

3. Note your database connection string:
   ```
   postgresql://postgres:[PASSWORD]@db.[PROJECT].supabase.co:5432/postgres
   ```

4. For async connections, use:
   ```
   postgresql+asyncpg://postgres:[PASSWORD]@db.[PROJECT].supabase.co:5432/postgres
   ```

## Step 2: Redis Setup (Upstash)

1. Create an Upstash account at https://upstash.com

2. Create a new Redis database

3. Note your Redis URL:
   ```
   redis://default:[PASSWORD]@[HOST]:6379
   ```

## Step 3: Backend Deployment (Fly.io)

### Option A: Fly.io

1. Install Fly CLI:
   ```bash
   curl -L https://fly.io/install.sh | sh
   ```

2. Login and create app:
   ```bash
   fly auth login
   fly apps create shopassist-api
   ```

3. Create `fly.toml` in backend directory:
   ```toml
   app = "shopassist-api"
   primary_region = "iad"
   
   [build]
     dockerfile = "../docker/Dockerfile.backend"
   
   [env]
     APP_ENV = "production"
     PORT = "8000"
   
   [http_service]
     internal_port = 8000
     force_https = true
     auto_stop_machines = true
     auto_start_machines = true
     min_machines_running = 1
   
   [[vm]]
     cpu_kind = "shared"
     cpus = 1
     memory_mb = 512
   ```

4. Set secrets:
   ```bash
   fly secrets set DATABASE_URL="postgresql+asyncpg://..."
   fly secrets set REDIS_URL="redis://..."
   fly secrets set ENCRYPTION_KEY="your-32-byte-key"
   fly secrets set JWT_SECRET="your-jwt-secret"
   fly secrets set OPENAI_API_KEY="sk-..." # if using OpenAI
   ```

5. Deploy:
   ```bash
   fly deploy
   ```

### Option B: Railway

1. Connect your GitHub repository to Railway

2. Create a new project and add a service from your repo

3. Set environment variables in the Railway dashboard

4. Railway will auto-deploy on push

## Step 4: Frontend Deployment (Vercel)

1. Install Vercel CLI:
   ```bash
   npm i -g vercel
   ```

2. Deploy from frontend directory:
   ```bash
   cd frontend
   vercel
   ```

3. Set environment variables in Vercel:
   - `NEXT_PUBLIC_API_BASE_URL`: Your backend URL (e.g., `https://shopassist-api.fly.dev/api/v1`)

4. For production deployment:
   ```bash
   vercel --prod
   ```

## Step 5: Widget CDN (Optional)

For the widget, you can:

1. Host on Vercel alongside the frontend
2. Use a CDN like Cloudflare or AWS CloudFront
3. Build and upload to your own static hosting

Build the widget:
```bash
cd widget
npm run build
```

The built file will be in `dist/widget.js`.

## Environment Variables Checklist

### Backend

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | Yes | PostgreSQL connection string |
| `REDIS_URL` | Yes | Redis connection string |
| `ENCRYPTION_KEY` | Yes | 32-byte Fernet key |
| `JWT_SECRET` | Yes | JWT signing secret |
| `APP_ENV` | Yes | `production` |
| `CORS_ORIGINS` | Yes | Allowed origins |
| `LLM_PROVIDER` | No | `ollama` or `openai_compat` |
| `OPENAI_API_KEY` | No* | Required if using OpenAI |
| `OLLAMA_BASE_URL` | No | Ollama server URL |

### Frontend

| Variable | Required | Description |
|----------|----------|-------------|
| `NEXT_PUBLIC_API_BASE_URL` | Yes | Backend API URL |

## Database Migrations

Run migrations after deploying the backend:

```bash
# Fly.io
fly ssh console -C "alembic upgrade head"

# Railway
railway run alembic upgrade head
```

Or create migrations locally and commit them:
```bash
alembic revision --autogenerate -m "description"
alembic upgrade head
```

## Celery Workers

For background tasks, deploy a separate worker service:

### Fly.io Worker

Create `fly.worker.toml`:
```toml
app = "shopassist-worker"

[build]
  dockerfile = "../docker/Dockerfile.backend"

[env]
  APP_ENV = "production"

[processes]
  worker = "celery -A shopassist.workers.celery_app worker -l info"
```

Deploy:
```bash
fly deploy -c fly.worker.toml
```

## Monitoring & Logs

### Fly.io
```bash
fly logs
fly status
```

### Vercel
- Check the Vercel dashboard for build logs
- Use Vercel Analytics for performance monitoring

## Security Checklist

- [ ] HTTPS enabled for all services
- [ ] Environment variables set securely (not in code)
- [ ] CORS origins restricted to your domains
- [ ] Rate limiting enabled
- [ ] Database credentials rotated
- [ ] JWT secret is strong and unique
- [ ] Encryption key backed up securely

## Scaling

### Backend
- Increase Fly.io machine count:
  ```bash
  fly scale count 3
  ```
- Upgrade machine size:
  ```bash
  fly scale vm shared-cpu-2x
  ```

### Database
- Upgrade Supabase plan for more connections
- Enable connection pooling with PgBouncer

### Redis
- Upgrade Upstash plan for higher throughput

## Troubleshooting

### Backend won't start
1. Check logs: `fly logs`
2. Verify environment variables are set
3. Check database connectivity

### Frontend build fails
1. Check Vercel build logs
2. Verify TypeScript types
3. Check environment variables

### Widget not loading
1. Check CORS configuration
2. Verify widget URL is correct
3. Check browser console for errors

### Database connection issues
1. Verify connection string format
2. Check if pgvector extension is enabled
3. Verify network connectivity
