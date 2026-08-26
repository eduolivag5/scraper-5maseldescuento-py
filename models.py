from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Noticia:
    titulo: str
    enlace: str
    imagen: str = ""
    contenido: str = ""


@dataclass
class ResultadoScraping:
    principal: Optional[Noticia] = None
    listado: List[Noticia] = field(default_factory=list)