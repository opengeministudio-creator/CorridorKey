FROM node:20-bookworm AS frontend-builder
WORKDIR /app/web-ui
COPY web-ui/package.json ./
RUN npm install
COPY web-ui/ ./
RUN npm run build

FROM python:3.11-slim AS runtime
WORKDIR /app

RUN pip install --no-cache-dir fastapi uvicorn[standard]

COPY api ./api
COPY --from=frontend-builder /app/web-ui/dist ./web-ui/dist

EXPOSE 8000
CMD ["uvicorn", "api.server:app", "--host", "0.0.0.0", "--port", "8000"]
