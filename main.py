from scraper import extraer_todas_las_noticias
from api.image_client import subir_imagen_a_api
from api.article_client import BusquedaFallida, buscar_articulo, id_imagen, subir_articulo_a_api

# Códigos de colores y formato ANSI para la consola
VERDE = "\033[92m"
ROJO = "\033[91m"
NEGRITA = "\033[1m"
GRIS = "\033[90m"
RESET = "\033[0m"


def procesar_y_guardar_noticia(item):
    if not item.titulo or not item.enlace:
        return

    try:
        # 1. ¿Ya esta guardada? Primero se mira, para no volver a subir su imagen en cada pasada
        try:
            existente = buscar_articulo(item.enlace)
        except BusquedaFallida as e:
            # Sin saber si existe no se sube nada: se crearia un duplicado
            print(f"{NEGRITA}{ROJO}[ERROR - No se pudo comprobar si ya existe: {e}]{RESET} {item.titulo}")
            return

        # 2. Imagen: la que ya tiene el articulo guardado; solo se sube si es nuevo o no tenia
        imagen_id = id_imagen(existente)
        if imagen_id is None and item.imagen:
            print(f"Subiendo imagen: {item.imagen}")
            imagen_guardada = subir_imagen_a_api(item.imagen, item.titulo)
            if isinstance(imagen_guardada, dict):
                if "data" in imagen_guardada and isinstance(imagen_guardada["data"], dict):
                    imagen_id = imagen_guardada["data"].get("id")
                elif "id" in imagen_guardada:
                    imagen_id = imagen_guardada.get("id")

        # 3. Crear el articulo, o actualizarlo solo si algo ha cambiado
        if imagen_id:
            resultado = subir_articulo_a_api(item.titulo, item.contenido, item.enlace, imagen_id, item.secciones, existente)

            if isinstance(resultado, dict):
                estado = resultado.get("status")
                if estado == "añadido":
                    print(f"{NEGRITA}{VERDE}[AÑADIDO OK]{RESET} {item.titulo}")
                elif estado == "actualizado":
                    print(f"{NEGRITA}{VERDE}[ACTUALIZADO OK]{RESET} {item.titulo}")
                elif estado == "sin cambios":
                    print(f"{GRIS}[SIN CAMBIOS]{RESET} {item.titulo}")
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