from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Noticia:
    titulo: str
    enlace: str
    imagen: str = ""
    contenido: str = ""
    # Secciones en las que la web original publica la noticia (p. ej. "opinion", "albacete-balompie")
    secciones: List[str] = field(default_factory=list)


@dataclass
class ResultadoScraping:
    principal: Optional[Noticia] = None
    listado: List[Noticia] = field(default_factory=list)