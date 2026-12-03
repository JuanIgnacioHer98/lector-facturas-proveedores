# Receta de la imagen de la API.
FROM python:3.13-slim

# uv: instala las dependencias rápido y exactamente según uv.lock
RUN pip install --no-cache-dir "uv>=0.11,<0.12"

WORKDIR /app

# 1) Primero solo las dependencias: Docker cachea esta capa y no reinstala
#    todo cada vez que cambias una línea de código.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# 2) Después el código
COPY . .

# El entorno virtual que creó uv va primero en el PATH
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
