# scraper.py
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


def extraer_imagen_alta_resolucion(elemento_img):
    srcset = elemento_img.get_attribute("srcset")
    if srcset:
        opciones = srcset.split(",")
        max_ancho = 0
        mejor_url = elemento_img.get_attribute("src")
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
        return mejor_url
    return elemento_img.get_attribute("src")


def convertir_a_markdown(contenedor_texto):
    lineas_markdown = []
    elementos = contenedor_texto.find_elements(By.CSS_SELECTOR, "p, blockquote")
    citados_procesados = set()

    for el in elementos:
        tag = el.tag_name.lower()
        texto = el.text.strip()
        if not texto:
            continue
        if tag == "blockquote":
            for p in el.find_elements(By.TAG_NAME, "p"):
                citados_procesados.add(p.text.strip())
            lineas_citadas = [f"> {linea.strip()}" for linea in texto.split("\n") if linea.strip()]
            lineas_markdown.append("\n".join(lineas_citadas) + "\n")
        elif tag == "p":
            if texto in citados_procesados:
                continue
            lineas_markdown.append(f"{texto}\n")

    return "\n".join(lineas_markdown)


def extraer_detalle_articulo(driver, url_noticia):
    detalle = {"imagen": "", "contenido": ""}
    try:
        driver.get(url_noticia)
        # Espera explícita hasta que cargue el contenedor del artículo (máximo 10 segundos, pero avanza al instante si carga antes)
        wait = WebDriverWait(driver, 10)
        section_contenido = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "section.contenido.contenido-noticia-single"))
        )

        img_elemento = section_contenido.find_element(By.TAG_NAME, "img")
        detalle["imagen"] = extraer_imagen_alta_resolucion(img_elemento)

        div_texto_single = section_contenido.find_element(By.CSS_SELECTOR, "div.contenido-texto-single")
        detalle["contenido"] = convertir_a_markdown(div_texto_single)
    except Exception as e:
        print(f"[!] Error al extraer detalle de {url_noticia}: {e}")
    return detalle


def extraer_todas_las_noticias(url_objetivo):
    options = Options()
    options.add_argument("--headless=new")  # Obligatorio para entornos de servidor sin pantalla
    options.add_argument("--no-sandbox")  # Obligatorio en Docker para evitar problemas de permisos de seguridad
    options.add_argument("--disable-dev-shm-usage")  # Evita problemas de memoria compartida en contenedores Linux

    #service = Service(ChromeDriverManager().install())
    #driver = webdriver.Chrome(service=service, options=options)
    driver = webdriver.Chrome(options=options)

    resultado_global = {"principal": {}, "listado": []}
    wait = WebDriverWait(driver, 10)

    try:
        print(f"[*] Navegando a la portada: {url_objetivo}")
        driver.get(url_objetivo)

        # 1. Recoger enlaces y títulos de la portada PRIMERO (sin navegar todavía)
        print("[*] Mapeando enlaces de la página principal...")

        # Artículo principal
        url_principal, titulo_principal = "", ""
        try:
            contenedor_principal = wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div.principal"))
            )
            noticia_portada = contenedor_principal.find_element(By.CSS_SELECTOR, "div.noticia-portada")
            url_principal = noticia_portada.find_element(By.TAG_NAME, "a").get_attribute("href")
            titulo_principal = noticia_portada.find_element(By.CSS_SELECTOR, "div.titulos h2").text
        except Exception as e:
            print(f"[!] No se pudo capturar el principal en fase de mapeo: {e}")

        # Listado de noticias
        datos_preliminares = []
        try:
            contenedor_listado = wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div.listado-noticias"))
            )
            elementos_noticias = contenedor_listado.find_elements(By.CSS_SELECTOR, "div[class*='noticia-listado']")

            for item in elementos_noticias:
                try:
                    enlace_elem = item.find_element(By.TAG_NAME, "a")
                    datos_preliminares.append({
                        "titulo": enlace_elem.find_element(By.TAG_NAME, "h2").text,
                        "enlace": enlace_elem.get_attribute("href")
                    })
                except:
                    continue
        except Exception as e:
            print(f"[!] No se pudo capturar el listado: {e}")

        print(f"[*] Mapeo completado. Se procesarán 1 principal y {len(datos_preliminares)} noticias del listado.")

        # 2. Procesar Artículo Principal
        if url_principal:
            print(f"[*] Procesando Principal: '{titulo_principal}'")
            detalle = extraer_detalle_articulo(driver, url_principal)
            resultado_global["principal"] = {
                "titulo": titulo_principal,
                "enlace": url_principal,
                "imagen": detalle["imagen"],
                "contenido": detalle["contenido"]
            }

        # 3. Procesar Listado de Noticias de forma secuencial rápida
        for noticia in datos_preliminares:
            print(f"[*] Procesando listado: '{noticia['titulo']}'")
            detalle = extraer_detalle_articulo(driver, noticia['enlace'])
            resultado_global["listado"].append({
                "titulo": noticia['titulo'],
                "enlace": noticia['enlace'],
                "imagen": detalle["imagen"],
                "contenido": detalle["contenido"]
            })

    except Exception as e:
        print(f"[!] Error general: {e}")
    finally:
        driver.quit()

    return resultado_global