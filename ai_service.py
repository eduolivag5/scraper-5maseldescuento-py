import os
import json
import time
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def procesar_articulo_con_ia(titulo, contenido):
    """
    Utiliza Gemini para generar un resumen y clasificar el artículo,
    incluyendo un pequeño respiro para evitar límites de tokens/peticiones.
    """
    if not contenido:
        return {
            "resumen": "Resumen no disponible.",
            "categoria_id": 1,
            "tipo_articulo_id": 2
        }

    prompt = f"""
    Analiza el siguiente artículo periodístico o de blog con atención al título y al contenido.

    Título: {titulo}
    Contenido: {contenido}

    Debes clasificar el artículo eligiendo estrictamente una de las siguientes categorías disponibles según su ID numérico:
    - 1: Fútbol
    - 2: Planea Energía
    - 3: Otros deportes
    - 4: Opinión
    - 5: Circuito Provincial

    REGLA DE ORO DE CLASIFICACIÓN: 
    - Si el título del artículo incluye explícitamente palabras como "OPINIÓN", "Columna", "Editorial" o se trata claramente de un artículo de opinión de autor, debes asignarle obligatoriamente la categoría **4 (Opinión)**, incluso si el tema principal tratado dentro del artículo sea el fútbol o cualquier otro deporte.

    Debes devolver un JSON estrictamente válido con la siguiente estructura:
    - "resumen": Un resumen conciso, profesional y atractivo del contenido que no supere los 180 caracteres.
    - "categoria_id": El número entero exacto (1, 2, 3, 4 o 5) correspondiente a la categoría más adecuada siguiendo la regla anterior.
    - "es_portada": Un valor booleano (`true` o `false`). Pon `true` si consideras que es una noticia principal, destacada o de portada, y `false` si es secundaria.
    """

    # Intentar hasta 3 veces si hay saturación de la API
    max_reintentos = 3
    for intento in range(max_reintentos):
        try:
            print(f"[*] Analizando artículo con IA (Gemini)... Intento {intento + 1}")
            response = client.models.generate_content(
                model='gemini-3.6-flash',
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.2,
                ),
            )

            resultado = json.loads(response.text)

            categoria_id = int(resultado.get("categoria_id", 1))
            if categoria_id not in [1, 2, 3, 4, 5]:
                categoria_id = 1

            es_portada = resultado.get("es_portada", False)
            tipo_articulo_id = 1 if es_portada else 2

            # ⏱️ Pausa corta de cortesía (2 segundos) tras cada llamada exitosa para espaciar las peticiones
            time.sleep(2)

            return {
                "resumen": resultado.get("resumen", "Resumen no disponible."),
                "categoria_id": categoria_id,
                "tipo_articulo_id": tipo_articulo_id
            }

        except Exception as e:
            print(f"[!] Advertencia en intento {intento + 1}: {e}")
            if intento < max_reintentos - 1:
                tiempo_espera = (intento + 1) * 5  # Espera progresiva: 5s, luego 10s...
                print(f"[*] Esperando {tiempo_espera} segundos antes de reintentar por saturación...")
                time.sleep(tiempo_espera)
            else:
                print(f"[!] Error definitivo al procesar con la IA, usando valores por defecto.")

    # Fallback si fallan todos los reintentos
    texto_plano = contenido.replace(">", "").strip()
    resumen_fallback = (texto_plano[:177] + "...") if len(texto_plano) > 180 else texto_plano
    return {
        "resumen": resumen_fallback,
        "categoria_id": 1,
        "tipo_articulo_id": 2
    }