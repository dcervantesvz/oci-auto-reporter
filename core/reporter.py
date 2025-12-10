from abc import ABC, abstractmethod
from typing import List, Dict, Optional

class Reporter(ABC):
    def __init__(self):
        self.stats = {"processed": 0, "success": 0, "warnings": 0, "errors": 0}

    @abstractmethod
    def fetch(self, scope: str, target: str) -> List[Dict]:
        """Obtiene los datos como lista de dicts (columnas -> valores)."""
        raise NotImplementedError

    @abstractmethod
    def headers(self) -> List[str]:
        """Devuelve las columnas (orden) para exportación a Excel."""
        raise NotImplementedError
