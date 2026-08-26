from io import BytesIO
import requests
from api.base_client import API_URL


def obtener_imagenes_existentes():
    try:
        response = requests.get(API_URL)
        if response.status_code == 200:
            res_json = response.json()
            if isinstance(res_json, dict) and "data" in res_json:
                data = res_json.get("data")
                return data if isinstance(data, list) else []
            elif isinstance(res_json, list):
                return res_json
    except Exception as e:
        pass
    return []


def subir_imagen_a_api(url_imagen, nombre_articulo):
    if not url_imagen:
        return None

    imagenes_registradas = obtener_imagenes_existentes()
    for img in imagenes_registradas:
        if isinstance(img, dict) and (img.get("url") == url_imagen or url_imagen in img.get("url", "")):
            return img

    try:
        response_img = requests.get(url_imagen, stream=True, timeout=10)
        if response_img.status_code != 200:
            return None

        url_limpia = url_imagen.split("?")[0]
        nombre_archivo = url_limpia.split("/")[-1]
        if not nombre_archivo or "." not in nombre_archivo:
            nombre_archivo = "imagen_noticia.jpg"

        files = {'file': (nombre_archivo, BytesIO(response_img.content), 'image/jpeg')}
        data = {'nombre': nombre_articulo, 'etiquetas': 'scraping, noticia'}

        response_post_img = requests.post(API_URL, files=files, data=data)

        if response_post_img.status_code == 200:
            res_json_img = response_post_img.json()
            if isinstance(res_json_img, dict):
                data_obj = res_json_img.get("data")
                if isinstance(data_obj, (dict, list)):
                    return data_obj
                if "id" in res_json_img:
                    return res_json_img
    except Exception as e:
        pass

    return None