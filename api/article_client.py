import requests
from ai_service import procesar_articulo_con_ia
from api.base_client import ARTICULOS_API_URL, generar_slug


def subir_articulo_a_api(titulo, contenido, enlace_original, imagen_id):
    if not titulo or not contenido:
        return None

    slug_generado = generar_slug(enlace_original)
    datos_ia = procesar_articulo_con_ia(titulo, contenido)

    payload = {
        "titulo": titulo,
        "slug": slug_generado,
        "resumen": datos_ia["resumen"],
        "contenido": contenido,
        "publicado": True,
        "categoria": {"id": datos_ia["categoria_id"]},
        "tipoArticulo": {"id": datos_ia["tipo_articulo_id"]},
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
        print(f"[!] Nota al consultar slug '{slug_generado}': {e}")

    if articulo_existente:
        articulo_id = articulo_existente.get("id")
        cambiado = (
            articulo_existente.get("titulo") != payload["titulo"] or
            articulo_existente.get("contenido") != payload["contenido"] or
            articulo_existente.get("resumen") != payload["resumen"] or
            articulo_existente.get("categoria", {}).get("id") != payload["categoria"]["id"] or
            articulo_existente.get("tipoArticulo", {}).get("id") != payload["tipoArticulo"]["id"] or
            (articulo_existente.get("imagen") and articulo_existente.get("imagen").get("id")) != (payload["imagen"] and payload["imagen"].get("id"))
        )

        if cambiado:
            print(f"[*] Actualizando artículo existente (ID: {articulo_id})...")
            try:
                response = requests.put(f"{ARTICULOS_API_URL}/{articulo_id}", json=payload)
                if response.status_code == 200:
                    print("[*] ¡Artículo actualizado con éxito!")
                    res_json = response.json()
                    return res_json.get("data") if isinstance(res_json, dict) and "data" in res_json else res_json
            except Exception as e:
                print(f"[!] Error al actualizar artículo: {e}")
        else:
            print(f"[*] El artículo ya está actualizado (ID: {articulo_id}).")
            return articulo_existente
        return None

    # Crear nuevo artículo
    try:
        print(f"[*] Guardando nuevo artículo: '{titulo}'...")
        response = requests.post(ARTICULOS_API_URL, json=payload)
        if response.status_code == 200:
            print("[*] ¡Artículo guardado con éxito!")
            res_json = response.json()
            return res_json.get("data") if isinstance(res_json, dict) and "data" in res_json else res_json
        else:
            print(f"[!] Error al guardar artículo. HTTP: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"[!] Excepción al crear artículo: {e}")

    return None