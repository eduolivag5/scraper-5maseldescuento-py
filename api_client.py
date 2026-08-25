# api_client.py
import re
import requests
from io import BytesIO
from ai_service import procesar_articulo_con_ia
import os
from dotenv import load_dotenv

# Carga las variables del archivo .env al entorno local
load_dotenv()

API_URL = os.getenv("API_URL")
ARTICULOS_API_URL = os.getenv("ARTICULOS_API_URL")


def obtener_imagenes_existentes():
    """Obtiene la lista de imágenes ya registradas en la API."""
    try:
        response = requests.get(API_URL)
        if response.status_code == 200:
            res_json = response.json()
            # Si la API devuelve un ApiResponse, la lista real está dentro de "data"
            if isinstance(res_json, dict) and "data" in res_json:
                data = res_json.get("data")
                return data if isinstance(data, list) else []
            # Si por el contrario devuelve directamente una lista plana
            elif isinstance(res_json, list):
                return res_json
    except Exception as e:
        print(f"[!] Error al conectar con la API para listar imágenes: {e}")
    return []


def subir_imagen_a_api(url_imagen, nombre_articulo):
    """
    Verifica si la imagen ya existe por su URL. Si no existe, la descarga
    y la sube a la API de Spring Boot. Devuelve directamente el diccionario completo de la imagen (o el objeto guardado).
    """
    if not url_imagen:
        return None

    imagenes_registradas = obtener_imagenes_existentes()
    for img in imagenes_registradas:
        if isinstance(img, dict) and (img.get("url") == url_imagen or url_imagen in img.get("url", "")):
            img_id = img.get("id")
            print(f"[*] La imagen ya existe en la API (ID: {img_id}). No se vuelve a subir.")
            return img

    try:
        print(f"[*] Descargando imagen para subir a la API: {url_imagen}")
        response_img = requests.get(url_imagen, stream=True, timeout=10)
        if response_img.status_code != 200:
            print(f"[!] No se pudo descargar la imagen desde la web.")
            return None

        url_limpia = url_imagen.split("?")[0]
        nombre_archivo = url_limpia.split("/")[-1]
        if not nombre_archivo or "." not in nombre_archivo:
            nombre_archivo = "imagen_noticia.jpg"

        files = {
            'file': (nombre_archivo, BytesIO(response_img.content), 'image/jpeg')
        }
        data = {
            'nombre': nombre_articulo,
            'etiquetas': 'scraping, noticia'
        }

        print(f"[*] Subiendo imagen a la API ({API_URL})...")
        response_post_img = requests.post(API_URL, files=files, data=data)

        if response_post_img.status_code == 200:
            print("[*] ¡Imagen subida y guardada con éxito en la API!")
            res_json_img = response_post_img.json()

            # Extraemos el objeto imagen con seguridad de la estructura ApiResponse
            if isinstance(res_json_img, dict):
                data_obj = res_json_img.get("data")

                # Si 'data' es un diccionario O una lista, lo devolvemos directamente
                if isinstance(data_obj, (dict, list)):
                    return data_obj

                if "id" in res_json_img:
                    return res_json_img

            print(f"[!] La respuesta de la subida de imagen no tiene un formato reconocido: {res_json_img}")
            return None
        else:
            print(
                f"[!] Error al subir la imagen a la API. Código HTTP: {response_post_img.status_code} - Respuesta: {response_post_img.text}")

    except Exception as e:
        print(f"[!] Excepción durante el proceso de subida de imagen: {e}")

    return None

def generar_slug(texto_o_url):
    """Genera un slug válido a partir de la URL o del título."""
    if not texto_o_url:
        return "articulo-sin-slug"

    if "http" in texto_o_url:
        partes = [p for p in texto_o_url.split("/") if p]
        if partes:
            return partes[-1]

    slug = texto_o_url.lower()
    slug = re.sub(r'[^a-z0-9\s-]', '', slug)
    slug = re.sub(r'[\s]+', '-', slug).strip('-')
    return slug


def subir_articulo_a_api(titulo, contenido, enlace_original, imagen_id):
    if not titulo or not contenido:
        return None

    slug_generado = generar_slug(enlace_original)

    # 1. Llamamos a la IA para obtener el resumen, la categoría y el tipo de artículo
    datos_ia = procesar_articulo_con_ia(titulo, contenido)

    # Preparamos el payload común
    payload = {
        "titulo": titulo,
        "slug": slug_generado,
        "resumen": datos_ia["resumen"],
        "contenido": contenido,
        "publicado": True,
        "categoria": {
            "id": datos_ia["categoria_id"]
        },
        "tipoArticulo": {
            "id": datos_ia["tipo_articulo_id"],
        },
        "usuario": {
            "id": 1,
        },
        "imagen": {
            "id": imagen_id
        } if imagen_id else None
    }

    # 2. Consultamos directamente a la API si el artículo ya existe mediante su slug
    articulo_existente = None
    try:
        slug_url = f"{ARTICULOS_API_URL}/slug/{slug_generado}"
        response_slug = requests.get(slug_url)

        if response_slug.status_code == 200:
            res_json = response_slug.json()
            # Extraemos el objeto real del artículo que está dentro de la propiedad "data"
            if isinstance(res_json, dict) and not res_json.get("error"):
                articulo_existente = res_json.get("data")
    except Exception as e:
        print(f"[!] Nota: El artículo con slug '{slug_generado}' no existe todavía o hubo un error al consultarlo: {e}")

    # 3. Si existe, extraemos su ID, comparamos campos y actualizamos con PUT si es necesario
    if articulo_existente:
        articulo_id = articulo_existente.get("id")

        cambiado = (
                articulo_existente.get("titulo") != payload["titulo"] or
                articulo_existente.get("contenido") != payload["contenido"] or
                articulo_existente.get("resumen") != payload["resumen"] or
                articulo_existente.get("categoria", {}).get("id") != payload["categoria"]["id"] or
                articulo_existente.get("tipoArticulo", {}).get("id") != payload["tipoArticulo"]["id"] or
                (articulo_existente.get("imagen") and articulo_existente.get("imagen").get("id")) != (
                        payload["imagen"] and payload["imagen"].get("id"))
        )

        if cambiado:
            print(
                f"[*] El artículo con slug '{slug_generado}' (ID: {articulo_id}) ya existe pero tiene cambios. Actualizando (PUT)...")
            try:
                update_url = f"{ARTICULOS_API_URL}/{articulo_id}"
                response = requests.put(update_url, json=payload)

                if response.status_code == 200:
                    print("[*] ¡Artículo actualizado con éxito!")
                    res_json = response.json()
                    return res_json.get("data") if isinstance(res_json, dict) and "data" in res_json else res_json
                else:
                    print(
                        f"[!] Error al actualizar el artículo. Código HTTP: {response.status_code} - Respuesta: {response.text}")
            except Exception as e:
                print(f"[!] Excepción durante la actualización del artículo: {e}")
        else:
            print(f"[*] El artículo ya existe y está actualizado (ID: {articulo_id}). No se requiere acción.")
            return articulo_existente

        return None

    # 4. Si no existe, lo creamos mediante POST
    try:
        print(f"[*] El artículo no existe. Guardando nuevo artículo en la API: '{titulo}'...")
        response = requests.post(ARTICULOS_API_URL, json=payload)

        if response.status_code == 200:
            print("[*] ¡Artículo guardado y enlazado con éxito!")
            res_json = response.json()
            return res_json.get("data") if isinstance(res_json, dict) and "data" in res_json else res_json
        else:
            print(f"[!] Error al guardar el artículo. Código HTTP: {response.status_code} - Respuesta: {response.text}")

    except Exception as e:
        print(f"[!] Excepción durante la creación del artículo: {e}")

    return None