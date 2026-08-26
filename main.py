from scraper import extraer_todas_las_noticias
from api.image_client import subir_imagen_a_api
from api.article_client import subir_articulo_a_api


def procesar_y_guardar_noticia(item):
    """Procesa de manera limpia la imagen y el artículo usando objetos."""
    if not item.titulo or not item.enlace:
        return

    # 1. Gestionar la imagen usando notación de punto (.imagen)
    imagen_id = None
    if item.imagen:
        imagen_guardada = subir_imagen_a_api(item.imagen, item.titulo)
        if isinstance(imagen_guardada, dict):
            if "data" in imagen_guardada and isinstance(imagen_guardada["data"], dict):
                imagen_id = imagen_guardada["data"].get("id")
            elif "id" in imagen_guardada:
                imagen_id = imagen_guardada.get("id")

    # 2. Gestionar el artículo
    if imagen_id:
        subir_articulo_a_api(item.titulo, item.contenido, item.enlace, imagen_id)
    else:
        print("[!] No se pudo asociar una imagen válida al artículo.")


def main():
    url_web = "https://www.5maseldescuento.es/"
    datos = extraer_todas_las_noticias(url_web)

    # Procesar Artículo Principal con punto
    if datos.principal:
        procesar_y_guardar_noticia(datos.principal)

    # Procesar Listado de Noticias con punto
    for art in datos.listado:
        procesar_y_guardar_noticia(art)


if __name__ == "__main__":
    main()