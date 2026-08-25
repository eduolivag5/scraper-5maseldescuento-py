# main.py
from scraper import extraer_todas_las_noticias
from api_client import subir_imagen_a_api, subir_articulo_a_api


def procesar_y_guardar_noticia(item):
    """Función auxiliar para procesar la imagen y el artículo de forma limpia."""
    titulo = item.get("titulo")
    enlace = item.get("enlace")
    url_imagen = item.get("imagen")
    contenido = item.get("contenido")

    if not titulo or not enlace:
        return

    # 1. Subir la imagen primero (o recuperarla si ya existe)
    imagen_id = None
    if url_imagen:
        imagen_guardada = subir_imagen_a_api(url_imagen, titulo)

        # Depuración rápida por si necesitas ver qué está devolviendo exactamente:
        # print("RESPUESTA RECIBIDA:", type(imagen_guardada), imagen_guardada)

        if isinstance(imagen_guardada, dict):
            # Caso A: Viene envuelto en el ApiResponse (la imagen está en 'data')
            if "data" in imagen_guardada and isinstance(imagen_guardada["data"], dict):
                imagen_id = imagen_guardada["data"].get("id")

            # Caso B: La API devuelve directamente el objeto de la imagen con su 'id'
            elif "id" in imagen_guardada:
                imagen_id = imagen_guardada.get("id")

    # 2. Subir el artículo enlazándolo con el ID de la imagen
    if imagen_id:
        subir_articulo_a_api(titulo, contenido, enlace, imagen_id)
    else:
        print(
            "[!] No se pudo asociar una imagen válida, el artículo se omitirá o se guardará sin imagen según requiera tu API.")


def main():
    url_web = "https://www.5maseldescuento.es/"

    datos = extraer_todas_las_noticias(url_web)

    # 1. Procesar Artículo Principal
    principal = datos.get("principal")
    if principal:
        procesar_y_guardar_noticia(principal)

    # 2. Procesar Listado de Noticias
    listado = datos.get("listado", [])
    if listado:
        for art in listado:
            procesar_y_guardar_noticia(art)


if __name__ == "__main__":
    main()