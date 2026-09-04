from io import BytesIO
import requests
from api.base_client import API_URL


def subir_imagen_a_api(url_imagen, nombre_articulo):
    if not url_imagen:
        print("DEBUG: url_imagen está vacía o es None")
        return None

    try:
        # Descargamos la imagen desde la URL de origen
        response_img = requests.get(url_imagen, stream=True, timeout=10)
        if response_img.status_code != 200:
            print(f"DEBUG: Error al descargar imagen. Status code: {response_img.status_code} para URL: {url_imagen}")
            return None

        # Limpiamos la URL y extraemos el nombre del archivo
        url_limpia = url_imagen.split("?")[0]
        nombre_archivo = url_limpia.split("/")[-1]
        if not nombre_archivo or "." not in nombre_archivo:
            nombre_archivo = "imagen_noticia.jpg"

        # Preparamos los datos para enviar directamente el POST al backend
        files = {'file': (nombre_archivo, BytesIO(response_img.content), 'image/jpeg')}
        data = {'nombre': nombre_articulo, 'etiquetas': 'scraping, noticia'}

        response_post_img = requests.post(API_URL, files=files, data=data)

        if response_post_img.status_code in [200, 201]:
            res_json_img = response_post_img.json()
            if isinstance(res_json_img, dict):
                data_obj = res_json_img.get("data")
                if isinstance(data_obj, (dict, list)):
                    return data_obj
                if "id" in res_json_img:
                    return res_json_img
        else:
            print(f"DEBUG: La API devolvió error al subir imagen. Status: {response_post_img.status_code}, Response: {response_post_img.text}")

    except Exception as e:
        print(f"DEBUG EXCEPTION en subir_imagen_a_api: {str(e)}")

    return None