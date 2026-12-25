from scraper import extraer_todas_las_noticias
from api.image_client import subir_imagen_a_api
from api.article_client import subir_articulo_a_api

# Códigos de colores y formato ANSI para la consola
VERDE = "\033[92m"
ROJO = "\033[91m"
NEGRITA = "\033[1m"
RESET = "\033[0m"


def procesar_y_guardar_noticia(item):
    if not item.titulo or not item.enlace:
        return

    try:
        # 1. Gestionar la imagen
        imagen_id = None
        if item.imagen:
            print(f"Intentando subir imagen desde: {item.imagen}")  # Depuración
            imagen_guardada = subir_imagen_a_api(item.imagen, item.titulo)
            print(f"Respuesta de la API de imagen: {imagen_guardada}")  # Depuración
            if isinstance(imagen_guardada, dict):
                if "data" in imagen_guardada and isinstance(imagen_guardada["data"], dict):
                    imagen_id = imagen_guardada["data"].get("id")
                elif "id" in imagen_guardada:
                    imagen_id = imagen_guardada.get("id")

        # 2. Gestionar el artículo y generar el log con formato de color
        if imagen_id:
            resultado = subir_articulo_a_api(item.titulo, item.contenido, item.enlace, imagen_id, item.secciones)

            if isinstance(resultado, dict):
                estado = resultado.get("status")
                if estado == "añadido":
                    print(f"{NEGRITA}{VERDE}[AÑADIDO OK]{RESET} {item.titulo}")
                elif estado == "actualizado":
                    print(f"{NEGRITA}{VERDE}[ACTUALIZADO OK]{RESET} {item.titulo}")
                else:
                    mensaje_error = resultado.get("mensaje", "Error desconocido en API")
                    print(f"{NEGRITA}{ROJO}[ERROR - {mensaje_error}]{RESET} {item.titulo}")
            else:
                print(f"{NEGRITA}{ROJO}[ERROR - Respuesta inesperada de la API]{RESET} {item.titulo}")
        else:
            print(f"{NEGRITA}{ROJO}[ERROR - No se pudo asociar una imagen válida]{RESET} {item.titulo}")

    except Exception as e:
        print(f"{NEGRITA}{ROJO}[ERROR - {str(e)}]{RESET} {item.titulo}")


def main():
    url_web = "https://www.5maseldescuento.es/"
    datos = extraer_todas_las_noticias(url_web)

    if datos.principal:
        procesar_y_guardar_noticia(datos.principal)

    for art in datos.listado:
        procesar_y_guardar_noticia(art)


if __name__ == "__main__":
    main()