import logging
import io
import json  # <--- IMPORTANTE
from google.cloud import storage
from google.cloud.exceptions import NotFound
import psycopg2
from src.config import settings
from src.services.api_client import ScraperClient
from src import emisores

logger = logging.getLogger(__name__)


class RagIngestionService:
    def __init__(self):
        self.api_client = ScraperClient()
        self.db_config = {
            "host": settings.DB_HOST,
            "port": settings.DB_PORT,
            "dbname": settings.DB_NAME,
            "user": settings.DB_USER,
            "password": settings.DB_PASSWORD,
            "options": f"-c search_path={settings.DB_SCHEMA},rag,public"
        }
        self.jsonl_entries = []  # <--- LISTA PARA ACUMULAR METADATOS

        try:
            self.storage_client = storage.Client(project=settings.PROJECT_ID)
            self.bucket_name = settings.RAG_BUCKET_NAME
            self._ensure_bucket_exists()
        except Exception as e:
            logger.error(f"❌ Error inicializando GCS Client: {e}")
            raise

    def _ensure_bucket_exists(self):
        try:
            self.storage_client.get_bucket(self.bucket_name)
        except NotFound:
            logger.warning(f"⚠️ El bucket '{self.bucket_name}' no existe. Creándolo...")
            self.storage_client.create_bucket(self.bucket_name, location=settings.LOCATION)
            logger.info(f"🎉 Bucket creado: {self.bucket_name}")

    def get_db_connection(self):
        return psycopg2.connect(**self.db_config)

    def upload_to_gcs(self, pdf_bytes, destination_path, custom_metadata):
        try:
            bucket = self.storage_client.bucket(self.bucket_name)
            blob = bucket.blob(destination_path)
            blob.metadata = custom_metadata

            f = io.BytesIO(pdf_bytes)
            blob.upload_from_file(f, content_type='application/pdf')

            return f"gs://{self.bucket_name}/{destination_path}"
        except Exception as e:
            logger.error(f"   ❌ Error subiendo a GCS: {e}")
            return None

    def add_to_manifest(self, gs_uri, rag_metadata):
        """
        Crea la entrada JSONL requerida por Vertex AI Search.
        """
        entry = {
            "id": rag_metadata['id_interno'],
            "jsonData": json.dumps({  # Vertex prefiere 'structData' o strings JSON
                "titulo": rag_metadata.get('nombre_archivo', 'Documento'),
                "empresa": rag_metadata['nombre_empresa'],
                "sector": rag_metadata['sector_economico'],
                "codigo": rag_metadata['codigo_emisor'],
                "url_origen": rag_metadata['url_origen'],
                "fecha": rag_metadata['fecha_descarga']
            }),
            "content": {
                "mimeType": "application/pdf",
                "uri": gs_uri
            }
        }
        self.jsonl_entries.append(json.dumps(entry))

    def upload_manifest_file(self):
        """
        Sube el archivo metadata.jsonl a la raíz del bucket.
        """
        if not self.jsonl_entries:
            logger.warning("⚠️ No hay entradas para el manifiesto JSONL.")
            return

        filename = "metadata.jsonl"
        content = "\n".join(self.jsonl_entries)

        try:
            bucket = self.storage_client.bucket(self.bucket_name)
            blob = bucket.blob(filename)
            blob.upload_from_string(content, content_type="application/jsonl")
            logger.info(f"\n📜 MANIFIESTO CREADO: gs://{self.bucket_name}/{filename}")
            logger.info("👉 AHORA: Ve a Vertex AI Search e importa ESTE archivo específico, no la carpeta.")
        except Exception as e:
            logger.error(f"❌ Error subiendo manifiesto: {e}")

    # ... (check_document_status y register_document se mantienen igual) ...
    def check_document_status(self, codigo_emisor, nombre_archivo, pdf_id):
        query = """
            SELECT id_pdf_origen, version 
            FROM rag.dim_documentos 
            WHERE codigo_emisor = %s AND nombre_archivo = %s AND es_vigente = TRUE
        """
        with self.get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (codigo_emisor, nombre_archivo))
                result = cur.fetchone()
        if not result: return False, True
        existing_id_pdf, _ = result
        if existing_id_pdf != pdf_id: return True, True
        return True, False

    def register_document(self, metadata, gs_uri):
        update_query = "UPDATE rag.dim_documentos SET es_vigente = FALSE WHERE codigo_emisor = %s AND nombre_archivo = %s AND es_vigente = TRUE"
        insert_query = """
            INSERT INTO rag.dim_documentos 
            (codigo_emisor, nombre_archivo, id_pdf_origen, tipo_documento, version, es_vigente, ruta_gcs)
            VALUES (%s, %s, %s, 'DOCUMENTO_RAG', (SELECT COALESCE(MAX(version), 0) + 1 FROM rag.dim_documentos d2 WHERE d2.codigo_emisor = %s AND d2.nombre_archivo = %s), TRUE, %s)
        """
        conn = self.get_db_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(update_query, (metadata['emisor'], metadata['nombre']))
                cur.execute(insert_query, (metadata['emisor'], metadata['nombre'], metadata['id'], metadata['emisor'],
                                           metadata['nombre'], gs_uri))
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Error BD: {e}")
        finally:
            conn.close()

    def process_issuer(self, codigo_emisor):
        try:
            data = self.api_client.obtener_datos_emisor(codigo_emisor)
        except Exception:
            return 0

        if not data: return 0

        nombre_emisor = data.get("nombre", "DESCONOCIDO")
        sector_emisor = data.get("sector", "OTROS")
        url_perfil = data.get("urlPerfil", "")
        archivos = data.get("archivos_Descargados", [])

        if not archivos: return 0

        print(f"\n🏢 {codigo_emisor} ({nombre_emisor}) | {len(archivos)} archivos")
        procesados = 0

        for archivo in archivos:
            nombre = archivo.get("nombreFisico")
            pdf_id = archivo.get("id")
            if not nombre: continue

            # Filtros
            if any(p in nombre for p in settings.EXCLUDED_PREFIXES):
                continue

            try:
                existe, nueva_version = self.check_document_status(codigo_emisor, nombre, pdf_id)

                # AUNQUE EXISTA EN BD, SI NO ESTÁ EN EL JSONL, DEBERÍAMOS AGREGARLO AL JSONL
                # PERO PARA SIMPLIFICAR, ASUMIREMOS QUE SI SE PROCESA, SE AGREGA.

                if existe and not nueva_version:
                    # OJO: Si ya existe en BD, igual necesitamos agregarlo al JSONL para que Google lo indexe
                    # si es que Google perdió el índice. Pero por ahora, solo procesamos nuevos.
                    print(f"   {nombre[:55]:<55} | ⏭️  Omitido")
                    continue

                # Metadatos
                rag_metadata = {
                    "codigo_emisor": str(codigo_emisor),
                    "nombre_empresa": str(nombre_emisor),
                    "sector_economico": str(sector_emisor),
                    "id_interno": str(pdf_id),
                    "fecha_descarga": str(archivo.get("fechaDescarga", "")),
                    "url_origen": str(archivo.get("urlOrigen", "")),
                    "url_perfil_bbv": str(url_perfil),
                    "nombre_archivo": nombre  # Agregado para el titulo
                }

                # Descarga y Subida
                pdf_bytes = self.api_client.descargar_pdf_bytes(pdf_id)
                if not pdf_bytes: continue

                ruta = f"{codigo_emisor}/{nombre}"
                gs_uri = self.upload_to_gcs(pdf_bytes, ruta, rag_metadata)

                if gs_uri:
                    self.register_document({
                        "emisor": codigo_emisor, "nombre": nombre, "id": pdf_id
                    }, gs_uri)

                    # --- AGREGAR AL MANIFIESTO ---
                    self.add_to_manifest(gs_uri, rag_metadata)

                    print(f"   {nombre[:55]:<55} | ✅ SUBIDO & LISTADO")
                    procesados += 1

            except Exception as e:
                print(f"   ❌ Error: {str(e)[:50]}")

        return procesados


def run_ingestion():
    service = RagIngestionService()
    total_docs = 0
    for emisor in emisores.lista_emisores:
        try:
            count = service.process_issuer(emisor)
            total_docs += count
        except Exception as e:
            logger.error(f"Error crítico en {emisor}: {e}")

    # AL FINAL DE TODO, SUBIMOS EL ARCHIVO MAESTRO
    service.upload_manifest_file()

    logger.info(f"✅ Ingesta RAG finalizada. Documentos listados en JSONL: {len(service.jsonl_entries)}")
    return total_docs