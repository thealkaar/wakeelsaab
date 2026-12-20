# Build the web client
FROM node:22-alpine AS web
WORKDIR /app/client
COPY client/package*.json ./
RUN npm ci
COPY client/ ./
RUN npm run build

# Package the API and web client together
FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-hin && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/app/ backend/app/
COPY backend/scripts/ backend/scripts/
COPY ["laws and acts pdf and dataset/", "laws and acts pdf and dataset/"]
COPY --from=web /app/client/dist/ client/dist/
WORKDIR /app/backend
RUN python scripts/build_index.py
ENV ENVIRONMENT=production
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
