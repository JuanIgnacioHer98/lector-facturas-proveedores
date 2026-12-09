"""Configuración de la aplicación.

pydantic-settings lee las variables de entorno (y el archivo .env si existe) y las
valida con tipos. Si falta una variable obligatoria, la app falla al arrancar con un
mensaje claro, en vez de fallar más tarde en mitad de una petición.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    almacen_dir: str = "almacen"


@lru_cache
def get_settings() -> Settings:
    """Devuelve la configuración, leída una sola vez."""
    return Settings()
