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


def subir_articulo_a_api(titulo, contenido, enlace_original, imagen_id, secciones=()):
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
    # Verificar si el artículo ya existe mediante su slug
    articulo_existente = None
    try:
        slug_url = f"{ARTICULOS_API_URL}/slug/{slug_generado}"
        response_slug = requests.get(slug_url)
        if response_slug.status_code == 200:
            res_json = response_slug.json()
            if isinstance(res_json, dict) and not res_json.get("error"):
                articulo_existente = res_json.get("data")
    except Exception as e:
        pass

    if articulo_existente:
        articulo_id = articulo_existente.get("id")
        cambiado = (
            articulo_existente.get("titulo") != payload["titulo"] or
            articulo_existente.get("contenido") != payload["contenido"] or
            articulo_existente.get("resumen") != payload["resumen"] or
            articulo_existente.get("badge") != payload["badge"] or
            articulo_existente.get("categoria", {}).get("id") != payload["categoria"]["id"] or
            articulo_existente.get("tipoArticulo", {}).get("id") != payload["tipoArticulo"]["id"] or
            (articulo_existente.get("imagen") and articulo_existente.get("imagen").get("id")) != (payload["imagen"] and payload["imagen"].get("id"))
        )

        if cambiado:
            try:
                response = requests.put(f"{ARTICULOS_API_URL}/{articulo_id}", json=payload)
                if response.status_code == 200:
                    return {"status": "actualizado", "data": response.json()}
                else:
                    return {"status": "error", "mensaje": f"HTTP {response.status_code}"}
            except Exception as e:
                return {"status": "error", "mensaje": str(e)}
        else:
            return {"status": "actualizado", "mensaje": "sin cambios necesarios"}

    # Crear nuevo artículo
    try:
        response = requests.post(ARTICULOS_API_URL, json=payload)
        if response.status_code == 200:
            return {"status": "añadido", "data": response.json()}
        else:
            return {"status": "error", "mensaje": f"HTTP {response.status_code} - {response.text}"}
    except Exception as e:
        return {"status": "error", "mensaje": str(e)}