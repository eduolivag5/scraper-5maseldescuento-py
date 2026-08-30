import os
import json
import time
from dotenv import load_dotenv
from mistralai.client import Mistral

load_dotenv()

api_key = os.getenv("MISTRAL_API_KEY")
client = Mistral(api_key=api_key)


def procesar_articulo_con_ia(titulo, contenido):
    if not contenido:
        return {
            "resumen": "Resumen no disponible.",
            "contenido_reescrito": "",
            "categoria_id": 1,
            "tipo_articulo_id": 2,
            "badge": "Actualidad"
        }

    prompt = f"""
    Analiza el siguiente artículo periodístico o de blog con atención al título y al contenido.

    Título: {titulo}
    Contenido: {contenido}

    Debes realizar cuatro tareas:
    1. **Resumen**: Un resumen conciso, profesional y atractivo del contenido que no supere los 180 caracteres.
    2. **Corrección y Reescritura**: Primero, corrige exhaustivamente todos los posibles errores gramaticales, ortográficos y de sintaxis que contenga el texto original. A continuación, reescribe el contenido completo con otras palabras (parafrasealo manteniendo intacto el significado original, los datos clave, nombres y fechas, pero logrando una redacción limpia, impecable, totalmente original y fresca en formato Markdown). Devuelve este campo estrictamente como una cadena de texto (String) plana en Markdown, NUNCA como un objeto o JSON anidado.
    3. **Clasificación**: Elige estrictamente una de las siguientes categorías disponibles según su ID numérico:
       - 1: Fútbol
       - 2: Planea Energía
       - 3: Otros deportes
       - 4: Opinión
       - 5: Circuito Provincial
    4. **Badge**: Genera una o dos palabras clave muy breves (máximo 3 palabras) que resuman o categoricen el foco principal del titular (por ejemplo: "Pablo Sáenz", "Pacheco OK", "Mensaje del Albacete", "Lesiones").

    REGLA DE ORO DE CLASIFICACIÓN: 
    - Si el título del artículo incluye explícitamente palabras como "OPINIÓN", "Columna", "Editorial" o se trata claramente de un artículo de opinión de autor, debes asignarle obligatoriamente la categoría **4 (Opinión)**, incluso si el tema principal tratado dentro del artículo sea el fútbol o cualquier otro deporte.

    Debes devolver un JSON estrictamente válido con la siguiente estructura exacta:
    - "resumen": (Texto del resumen)
    - "contenido_reescrito": (Texto plano completo del artículo corregido y reescrito en formato Markdown)
    - "categoria_id": (Número entero 1, 2, 3, 4 o 5)
    - "es_portada": (Booleano true o false)
    - "badge": (Texto corto de 1 a 3 palabras para categorizar el titular)
    """

    try:
        response = client.chat.complete(
            model="mistral-small-latest",
            messages=[
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.4,
        )

        respuesta_ia_texto = response.choices[0].message.content
        resultado = json.loads(respuesta_ia_texto)

        categoria_id = int(resultado.get("categoria_id", 1))
        if categoria_id not in [1, 2, 3, 4, 5]:
            categoria_id = 1

        es_portada = resultado.get("es_portada", False)
        tipo_articulo_id = 1 if es_portada else 2

        # --- VALIDACIÓN DE SEGURIDAD PARA EL CONTENIDO ---
        contenido_ia = resultado.get("contenido_reescrito", contenido)

        if isinstance(contenido_ia, dict):
            contenido_ia = "\n\n".join([str(v) for v in contenido_ia.values() if isinstance(v, str)])
        elif not isinstance(contenido_ia, str):
            contenido_ia = str(contenido_ia)

        if not contenido_ia.strip():
            contenido_ia = contenido
        # -----------------------------------------------

        resumen_ia = str(resultado.get("resumen", "Resumen no disponible."))
        badge_ia = str(resultado.get("badge", "Actualidad")).strip()

        time.sleep(1)

        return {
            "resumen": resumen_ia,
            "contenido_reescrito": contenido_ia,
            "categoria_id": categoria_id,
            "tipo_articulo_id": tipo_articulo_id,
            "badge": badge_ia
        }

    except Exception as e:
        print(f"\n[IA Error - '{titulo}']: {str(e)}")
        texto_plano = contenido.replace(">", "").strip()
        resumen_fallback = (texto_plano[:177] + "...") if len(texto_plano) > 180 else texto_plano
        return {
            "resumen": resumen_fallback,
            "contenido_reescrito": contenido,
            "categoria_id": 1,
            "tipo_articulo_id": 2,
            "badge": "Actualidad"
        }