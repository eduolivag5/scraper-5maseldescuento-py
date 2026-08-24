# scraper.py
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin


def extraer_imagen_alta_resolucion(elemento_img, url_base):
    if not elemento_img:
        return ""

    srcset = elemento_img.get("srcset")
    src = elemento_img.get("src", "")

    mejor_url = src
    if srcset:
        opciones = srcset.split(",")
        max_ancho = 0
        for opcion in opciones:
            partes = opcion.strip().split(" ")
            if len(partes) == 2:
                try:
                    ancho = int(partes[1].replace("w", ""))
                    if ancho > max_ancho:
                        max_ancho = ancho
                        mejor_url = partes[0]
                except ValueError:
                    continue

    # Asegurar que la URL sea absoluta si viene en ruta relativa
    return urljoin(url_base, mejor_url)


def convertir_a_markdown(contenedor_texto):
    if not contenedor_texto:
        return ""

    lineas_markdown = []
    elementos = contenedor_texto.select("p, blockquote")
    citados_procesados = set()

    for el in elementos:
        tag = el.name.lower()
        texto = el.get_text(strip=True)
        if not texto:
            continue

        if tag == "blockquote":
            for p in el.select("p"):
                citados_procesados.add(p.get_text(strip=True))
            lineas_citadas = [f"> {linea.strip()}" for linea in texto.split("\n") if linea.strip()]
            lineas_markdown.append("\n".join(lineas_citadas) + "\n")
        elif tag == "p":
            if texto in citados_procesados:
                continue
            lineas_markdown.append(f"{texto}\n")

    return "\n".join(lineas_markdown)


def extraer_detalle_articulo(soup_detalle, url_noticia):
    detalle = {"imagen": "", "contenido": ""}
    try:
        section_contenido = soup_detalle.select_one("section.contenido.contenido-noticia-single")
        if not section_contenido:
            return detalle

        img_elemento = section_contenido.select_one("img")
        detalle["imagen"] = extraer_imagen_alta_resolucion(img_elemento, url_noticia)

        div_texto_single = section_contenido.select_one("div.contenido-texto-single")
        detalle["contenido"] = convertir_a_markdown(div_texto_single)
    except Exception as e:
        print(f"[!] Error al extraer detalle de {url_noticia}: {e}")
    return detalle


def obtener_soup_pagina(url):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    response = requests.get(url, headers=headers, timeout=15)
    response.raise_for_status()
    return BeautifulSoup(response.text, 'html.parser')


def extraer_todas_las_noticias(url_objetivo):
    resultado_global = {"principal": {}, "listado": []}

    try:
        print(f"[*] Navegando a la portada: {url_objetivo}")
        soup = obtener_soup_pagina(url_objetivo)

        # 1. Recoger enlaces y títulos de la portada
        print("[*] Mapeando enlaces de la página principal...")

        # Artículo principal
        url_principal, titulo_principal = "", ""
        contenedor_principal = soup.select_one("div.principal")
        if contenedor_principal:
            noticia_portada = contenedor_principal.select_one("div.noticia-portada")
            if noticia_portada:
                a_tag = noticia_portada.select_one("a")
                h2_tag = noticia_portada.select_one("div.titulos h2")
                if a_tag and h2_tag:
                    url_principal = urljoin(url_objetivo, a_tag.get("href"))
                    titulo_principal = h2_tag.get_text(strip=True)

        # Listado de noticias
        datos_preliminares = []
        contenedor_listado = soup.select_one("div.listado-noticias")
        if contenedor_listado:
            elementos_noticias = contenedor_listado.select("div[class*='noticia-listado']")
            for item in elementos_noticias:
                try:
                    enlace_elem = item.select_one("a")
                    h2_elem = enlace_elem.select_one("h2") if enlace_elem else None
                    if enlace_elem and h2_elem:
                        datos_preliminares.append({
                            "titulo": h2_elem.get_text(strip=True),
                            "enlace": urljoin(url_objetivo, enlace_elem.get("href"))
                        })
                except:
                    continue

        print(f"[*] Mapeo completado. Se procesarán 1 principal y {len(datos_preliminares)} noticias del listado.")

        # 2. Procesar Artículo Principal
        if url_principal:
            print(f"[*] Procesando Principal: '{titulo_principal}'")
            soup_detalle = obtener_soup_pagina(url_principal)
            detalle = extraer_detalle_articulo(soup_detalle, url_principal)
            resultado_global["principal"] = {
                "titulo": titulo_principal,
                "enlace": url_principal,
                "imagen": detalle["imagen"],
                "contenido": detalle["contenido"]
            }

        # 3. Procesar Listado de Noticias de forma secuencial
        for noticia in datos_preliminares:
            print(f"[*] Procesando listado: '{noticia['titulo']}'")
            soup_detalle = obtener_soup_pagina(noticia['enlace'])
            detalle = extraer_detalle_articulo(soup_detalle, noticia['enlace'])
            resultado_global["listado"].append({
                "titulo": noticia['titulo'],
                "enlace": noticia['enlace'],
                "imagen": detalle["imagen"],
                "contenido": detalle["contenido"]
            })

    except Exception as e:
        print(f"[!] Error general: {e}")

    return resultado_global