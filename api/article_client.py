import requests
from api.base_client import ARTICULOS_API_URL, generar_slug
from categorias import clasificar_por_reglas

TIPO_ARTICULO_NORMAL = 2
LONGITUD_RESUMEN = 180


def generar_resumen(contenido):
    """Comienzo del texto original, sin marcas de cita, cortado a 180 caracteres."""
    texto = contenido.replace(">", "").strip()
    if len(texto) <= LONGITUD_RESUMEN:
        return texto
    return texto[:LONGITUD_RESUMEN - 3] + "..."


class BusquedaFallida(Exception):
    """No se ha podido saber si el artículo existe (API caída, error 5xx...)."""


def buscar_articulo(enlace_original):
    """
    El artículo ya guardado con el slug de este enlace, o None si no existe.
    Lanza BusquedaFallida si no se puede saber: así nunca se crea un duplicado por un fallo de red.
    """
    slug_url = f"{ARTICULOS_API_URL}/slug/{generar_slug(enlace_original)}"
    try:
        response = requests.get(slug_url, timeout=15)
    except requests.RequestException as e:
        raise BusquedaFallida(str(e)) from e
    if response.status_code == 404:
        return None
    if response.status_code != 200:
        raise BusquedaFallida(f"HTTP {response.status_code} al buscar el artículo")
    res_json = response.json()
    if isinstance(res_json, dict) and not res_json.get("error"):
        return res_json.get("data")
    return None


def id_imagen(articulo):
    """Id de la imagen de un artículo guardado, o None si no tiene."""
    imagen = (articulo or {}).get("imagen")
    return imagen.get("id") if isinstance(imagen, dict) else None


def subir_articulo_a_api(titulo, contenido, enlace_original, imagen_id, secciones=(), articulo_existente=None):
    """Crea el artículo o, si se pasa el ya guardado (de buscar_articulo), lo actualiza solo si algo ha cambiado."""
    if not titulo or not contenido:
        return {"status": "error", "mensaje": "Título o contenido vacíos."}

    slug_generado = generar_slug(enlace_original)

    # Se guarda tal cual viene de la web original; la categoría la deciden las reglas de categorias.py
    payload = {
        "titulo": titulo,
        "slug": slug_generado,
        "resumen": generar_resumen(contenido),
        "contenido": contenido,
        "badge": "Actualidad",
        "publicado": True,
        "categoria": {"id": clasificar_por_reglas(titulo, contenido, secciones)},
        "tipoArticulo": {"id": TIPO_ARTICULO_NORMAL},
        "usuario": {"id": 1},
        "imagen": {"id": imagen_id} if imagen_id else None
    }
    if articulo_existente:
        articulo_id = articulo_existente.get("id")
        cambiado = (
            articulo_existente.get("titulo") != payload["titulo"] or
            articulo_existente.get("contenido") != payload["contenido"] or
            articulo_existente.get("resumen") != payload["resumen"] or
            articulo_existente.get("badge") != payload["badge"] or
            articulo_existente.get("categoria", {}).get("id") != payload["categoria"]["id"] or
            articulo_existente.get("tipoArticulo", {}).get("id") != payload["tipoArticulo"]["id"] or
            id_imagen(articulo_existente) != imagen_id
        )

        if cambiado:
            try:
                response = requests.put(f"{ARTICULOS_API_URL}/{articulo_id}", json=payload, timeout=30)
                if response.status_code == 200:
                    return {"status": "actualizado", "data": response.json()}
                else:
                    return {"status": "error", "mensaje": f"HTTP {response.status_code}"}
            except Exception as e:
                return {"status": "error", "mensaje": str(e)}
        else:
            return {"status": "sin cambios"}

    # Crear nuevo artículo
    try:
        response = requests.post(ARTICULOS_API_URL, json=payload, timeout=30)
        if response.status_code == 200:
            return {"status": "añadido", "data": response.json()}
        else:
            return {"status": "error", "mensaje": f"HTTP {response.status_code} - {response.text}"}
    except Exception as e:
        return {"status": "error", "mensaje": str(e)}