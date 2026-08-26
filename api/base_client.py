import os
from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv("API_URL")
ARTICULOS_API_URL = os.getenv("ARTICULOS_API_URL")


def generar_slug(texto_o_url):
    """Genera un slug válido a partir de la URL o del título."""
    if not texto_o_url:
        return "articulo-sin-slug"

    if "http" in texto_o_url:
        partes = [p for p in texto_o_url.split("/") if p]
        if partes:
            return partes[-1]

    import re
    slug = texto_o_url.lower()
    slug = re.sub(r'[^a-z0-9\s-]', '', slug)
    slug = re.sub(r'[\s]+', '-', slug).strip('-')
    return slug