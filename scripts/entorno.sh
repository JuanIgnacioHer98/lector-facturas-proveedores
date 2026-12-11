# Prepara la terminal para trabajar en el backend, en un solo comando.
#
# Uso, desde la raíz del repo:
#     source scripts/entorno.sh
#
# Hay que usar "source" y no "bash scripts/entorno.sh": con "bash" el script corre
# en una terminal hija que se cierra al terminar y se lleva las variables con ella.
# Con "source" las variables quedan cargadas en TU terminal.
#
# Qué hace:
#   1. Levanta Postgres (docker compose up -d db). Si ya estaba levantado, no hace nada.
#   2. Carga todas las variables del .env (incluida GEMINI_API_KEY) sin mostrarlas.
#   3. Cambia el host de DATABASE_URL de "db" a "localhost": "db" solo existe dentro
#      de Docker; la API que corrés con uvicorn en la VM llega a Postgres por localhost.
#   4. Te deja en la carpeta backend/.
#
# Ojo: no usar "exit" ni "set -e" acá; con "source" cerrarían tu terminal.

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [ ! -f "$RAIZ/.env" ]; then
    echo "No encuentro $RAIZ/.env. Copiá .env.example como .env y completalo."
    return 1
fi

docker compose -f "$RAIZ/docker-compose.yml" up -d db

set -a # todo lo que se defina a partir de acá se exporta solo
# shellcheck disable=SC1091
source "$RAIZ/.env"
set +a

export DATABASE_URL="${DATABASE_URL/@db:/@localhost:}"

cd "$RAIZ/backend" || return 1

if [ -z "$GEMINI_API_KEY" ]; then
    echo "Aviso: GEMINI_API_KEY está vacía; la extracción con IA va a fallar."
fi
echo "Entorno listo. Estás en $(pwd). Base: ${DATABASE_URL##*@}"
