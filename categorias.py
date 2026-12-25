"""
Categorías de la API y clasificación por reglas.

La categoría de cada noticia la deciden solo estas reglas, a partir del titular, el texto y
la sección en la que la publica la web original (esta última solo se usa para Opinión).
"""
import re
import unicodedata

# IDs tal como están en la tabla "categorias" de la API
FUTBOL = 1     # Albacete: todo lo que sea fútbol
ENERGIA = 2    # Energía: noticias de la ciudad que no son de deporte
DEPORTES = 3   # Deportes: deporte que no es fútbol
OPINION = 4    # Opinión
CIRCUITO = 5   # Circuito: correr, atletismo y ciclismo

CATEGORIAS_VALIDAS = {FUTBOL, ENERGIA, DEPORTES, OPINION, CIRCUITO}

# Sección de la web original que se respeta tal cual
SECCION_OPINION = "opinion"

PALABRAS_CIRCUITO = [
    # Correr y atletismo
    r"atletismo", r"atletas?", r"maraton", r"media maraton", r"san silvestre", r"campo a traves",
    r"trail", r"running", r"runners?", r"social run", r"carreras? por", r"corredor(?:a|es|as)?", r"carreras? (?:popular|populares|solidaria|urbana|nocturna|de montana|pedestre)",
    r"\d+ ?k", r"\d+ ?km", r"legua", r"milla", r"marcha atletica", r"pista cubierta", r"velocistas?", r"fondistas?",
    # Ciclismo
    r"ciclismo", r"ciclistas?", r"pogacar", r"la vuelta$", r"(?:paso de|etapa de) la vuelta", r"btt", r"mtb", r"bicicletas?", r"bicis?", r"vuelta ciclista", r"peloton", r"etapas?",
    # Pruebas combinadas de correr y bici
    r"triatlon", r"duatlon",
]

PALABRAS_FUTBOL = [
    r"futbol", r"futbolistas?", r"balompie", r"albacete bp", r"laliga", r"la liga", r"hypermotion",
    r"segunda division", r"segunda", r"primera federacion", r"segunda federacion", r"tercera federacion", r"copa del rey",
    r"goles?", r"goleador", r"penaltis?", r"fichajes?", r"refuerzos? invernal(?:es)?", r"delanteros?", r"porteros?", r"porteria",
    r"centrocampistas?", r"once", r"mercado de invierno", r"vestuarios?", r"arbitraje", r"arbitro", r"cta", r"var",
    r"alba", r"alba femenino", r"albacete femenino", r"albacetistas?", r"etxeberria", r"joseba", r"mister", r"canteranos?",
    r"carlos belmonte", r"cesped", r"copa(?! davis| btt| trail| leyendas| de espana| diputacion)", r"copero", r"cronica", r"contracronica", r"previa",
    r"banquillo", r"alineacion", r"rfef", r"atletico albacete", r"filial", r"toche",
    # Rivales habituales en Segunda
    r"oviedo", r"tenerife", r"ceuta", r"almeria", r"castellon", r"mallorca", r"eldense", r"eibar", r"leganes",
    r"valladolid", r"sporting", r"racing", r"zaragoza", r"cordoba", r"granada", r"malaga", r"cadiz", r"huesca",
    r"mirandes", r"burgos", r"andorra", r"cultural leonesa", r"las palmas", r"cartagena", r"real murcia",
    # El club se nombra con artículo ("el Albacete", "este Albacete"); la ciudad, sin él
    r"(?:el|del|al|este|su) albacete(?! basket| bsr)",
]

# Noticias de la ciudad que no son de deporte
PALABRAS_CIUDAD = [
    r"navidad cultural", r"navidad", r"navidena?s?", r"reyes magos", r"papa noel", r"cabalgatas?",
    r"feria(?! deportiva)", r"recinto ferial", r"pregon", r"conciertos?", r"teatro", r"flamenco", r"musica", r"zambomba",
    r"exposicion", r"museo", r"festival", r"cine", r"iluminacion", r"encendido", r"gastronomi[ac]", r"tapas?", r"croquetas?",
    r"turismo", r"turistic[oa]s?", r"cultura", r"cultural", r"violencia machista", r"igualdad", r"vial verde", r"carril bici",
    r"movilidad", r"autobus(?:es)?", r"zona naranja", r"luto", r"decoracion", r"regalos?",
]

# Palabras de cualquier deporte: ayudan a separar deporte de noticias de la ciudad
PALABRAS_GENERICAS = [
    r"partidos?", r"jugador(?:a|es|as)?", r"equipos?", r"temporada", r"victoria", r"derrota", r"empate", r"plantilla",
    r"convocatoria", r"convoca", r"lesion(?:ado|ada)?", r"entrenamientos?", r"entrenador", r"clasificacion", r"liga",
    r"descenso", r"ascenso", r"jornada", r"aficion", r"\d+ ?- ?\d+",
]

PALABRAS_DEPORTES = [
    r"deportes?", r"deportivos?", r"deportistas?", r"baloncesto", r"basket", r"bsr", r"superliga", r"balonmano",
    r"voleibol", r"voley", r"tenis", r"padel", r"natacion", r"nadador(?:a|es|as)?", r"judo", r"karate", r"taekwondo", r"boxeo", r"rugby", r"hockey", r"futbol sala", r"ajedrez",
    r"orientacion", r"gimnasia", r"trampolin", r"patinaje", r"golf", r"tiro con arco", r"escalada", r"remo", r"piraguismo",
    r"motociclismo", r"automovilismo", r"rally", r"cross country", r"senderismo", r"petanca", r"galgos",
    r"campeonato", r"torneo", r"trofeo", r"medallas?", r"campeon(?:a|es|as)?", r"olimpic[oa]s?", r"paralimpic[oa]s?",
    r"dragones",
]


def normalizar(texto):
    """Minúsculas y sin tildes, para comparar sin depender de cómo esté escrito."""
    texto = unicodedata.normalize("NFD", texto or "").lower()
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def _contar(patrones, texto):
    return sum(len(re.findall(rf"\b(?:{p})\b", texto)) for p in patrones)


# Formatos de columna en el titular: "(Opinión)", secciones fijas de opinión o «...», por Autor
PATRONES_OPINION = [
    r"\bopinion\b", r"^desde gol norte", r"^la esquina del belmonte", r"^in memoriam", r"^editorial\b",
    r"^tribuna\b", r"^columna\b", r'["»”]\s*,\s*por [a-z]',
]


def es_opinion(titulo, secciones=()):
    """
    Opinión si el titular tiene formato de columna o si la web original lo publica solo en su sección
    de opinión (algunas noticias generales, como felicitaciones, aparecen en todas las secciones a la vez).
    """
    t = normalizar(titulo).strip()
    solo_opinion = set(secciones) - {"5maseldescuento"} == {SECCION_OPINION}
    return solo_opinion or any(re.search(p, t) for p in PATRONES_OPINION)


def clasificar_por_reglas(titulo, contenido="", secciones=()):
    """Devuelve el id de categoría. El titular pesa más que el cuerpo."""
    if es_opinion(titulo, secciones):
        return OPINION

    t = normalizar(titulo)
    c = normalizar(contenido)[:4000]

    def puntos(patrones):
        return _contar(patrones, t) * 3 + _contar(patrones, c)

    # Circuito solo con pistas en el titular o muchas en el cuerpo: una mención suelta a bicis o kilómetros no basta
    circuito_titular = _contar(PALABRAS_CIRCUITO, t)
    circuito = circuito_titular * 3 + _contar(PALABRAS_CIRCUITO, c)
    if circuito_titular == 0 and circuito < 5:
        circuito = 0
    # "fútbol sala" no es fútbol: se descuenta de fútbol y cuenta como otro deporte
    sala = puntos([r"futbol sala"])
    futbol = puntos(PALABRAS_FUTBOL) - sala
    deportes = puntos(PALABRAS_DEPORTES)
    genericas = puntos(PALABRAS_GENERICAS)
    ciudad = puntos(PALABRAS_CIUDAD)

    # Noticias de la ciudad que mencionan algo de deporte de pasada (Feria, Navidad, conciertos...)
    if circuito_titular == 0 and ciudad >= 3 and ciudad > futbol + deportes + circuito:
        return ENERGIA
    if circuito >= 3 and circuito >= futbol:
        return CIRCUITO
    if futbol >= 3 and futbol >= deportes:
        return FUTBOL
    if deportes + genericas + futbol + circuito >= 3:
        return DEPORTES
    return ENERGIA
