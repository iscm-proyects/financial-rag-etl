import requests
from src.config import settings

class ScraperClient:
    def __init__(self):
        self.base_url = settings.SCRAPER_BASE_URL
        self.headers = {
            "Content-Type": "application/json"
        }
        # YA NO NECESITAMOS self.no_proxy_config
        # Requests usará automáticamente os.environ["NO_PROXY"] que definimos en main.py

    def obtener_datos_emisor(self, codigo_emisor: str) -> dict:
        url = f"{self.base_url}/scraper/emisor/{codigo_emisor}"
        try:
            print(f"📡 Consultando API: {url}")
            # Quitamos el parámetro proxies=...
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"❌ Error obteniendo emisor {codigo_emisor}: {e}")
            return None

    def descargar_pdf_bytes(self, pdf_id: int) -> bytes:
        url = f"{self.base_url}/scraper/descargar/bbv/{pdf_id}"
        try:
            print(f"⬇️ Descargando PDF ID {pdf_id}...")
            # Quitamos el parámetro proxies=...
            response = requests.get(url, headers=self.headers, timeout=30, stream=True)
            response.raise_for_status()
            return response.content
        except requests.exceptions.RequestException as e:
            print(f"❌ Error descargando PDF ID {pdf_id}: {e}")
            return None