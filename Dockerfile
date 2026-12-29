FROM node:22-bookworm-slim AS assets
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY tailwind.config.js ./
COPY static/app.css static/
COPY static/theme/ static/theme/
COPY ["Assets/FBR Pakistan Glossy Emblem.png", "Assets/pakistan-customs-logo.png", "Assets/"]
COPY templates/ templates/
RUN npm run build

FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-dejavu-core && rm -rf /var/lib/apt/lists/* \
    && useradd -m web && mkdir media && chown web media
COPY requirements.txt requirements-s3.txt ./
ARG WITH_S3=0
RUN if [ "$WITH_S3" = 1 ]; then pip install --no-cache-dir -r requirements-s3.txt; else pip install --no-cache-dir -r requirements.txt; fi
COPY manage.py gunicorn.conf.py ./
COPY config/ config/
COPY accounts/ accounts/
COPY organization/ organization/
COPY shifts/ shifts/
COPY cases/ cases/
COPY custody/ custody/
COPY tools/ tools/
COPY reference/ reference/
COPY templates/ templates/
COPY --from=assets /app/static/build/ static/build/
RUN chmod -R a+rX accounts/migrations organization/migrations cases/migrations custody/migrations shifts/migrations \
    && SECRET_KEY=build-only DATABASE_URL=postgresql://localhost/build python manage.py collectstatic --noinput
USER web
EXPOSE 8000
CMD ["sh","-c","python manage.py migrate --noinput && python -m config.demo_accounts && unset APP_MASTER_KEY DEMO_ADMIN_PASSWORD DEMO_OFFICER_PASSWORD && exec gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000}"]
