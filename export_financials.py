import json
import logging
import hashlib
import datetime
from decimal import Decimal
import psycopg2
from google.cloud import storage
from src.config import settings

# Configuración de logs
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FinancialExporter:
    def __init__(self):
        self.bucket_name = settings.RAG_BUCKET_NAME
        self.output_filename = "structured_financials.jsonl"

        self.conn = psycopg2.connect(
            host=settings.DB_HOST,
            port=settings.DB_PORT,
            dbname=settings.DB_NAME,
            user=settings.DB_USER,
            password=settings.DB_PASSWORD
        )

    def generate_unique_id(self, empresa, cuenta, fecha):
        unique_str = f"{empresa}_{cuenta}_{str(fecha)}"
        return hashlib.md5(unique_str.encode()).hexdigest()

    def serialize_value(self, obj):
        if isinstance(obj, (datetime.date, datetime.datetime)):
            return obj.isoformat()
        if isinstance(obj, Decimal):
            return float(obj)
        return obj

    def clean_column_name(self, name):
        return name.lower().replace("ó", "o").replace("í", "i").replace(" ", "_")

    def run(self):
        logger.info("🚀 Generando JSONL LIMPIO (Sin bloque 'content')...")
        cursor = self.conn.cursor()

        query = """
        SELECT
            f.fecha_reporte AS "Fecha",
            sec.nombre_sector AS "Sector",
            e.codigo_empresa AS "Empresa",
            c.codigo_cuenta AS "Cuenta",
            c.nombre_cuenta AS "Descripcion",
            f.valor AS "Monto"
        FROM bbrr_eeff.fact_balances f
        JOIN bbrr_eeff.dim_empresas e ON f.id_empresa = e.id_empresa
        JOIN bbrr_eeff.dim_sectores sec ON e.id_sector = sec.id_sector
        JOIN bbrr_eeff.dim_cuentas c ON f.id_cuenta = c.id_cuenta
        ORDER BY e.codigo_empresa, c.codigo_cuenta NULLS LAST, c.id_cuenta;
        """

        cursor.execute(query)
        rows = cursor.fetchall()
        columns = [self.clean_column_name(desc[0]) for desc in cursor.description]

        jsonl_buffer = ""
        count = 0

        for row in rows:
            row_dict = {}
            for i, col_name in enumerate(columns):
                row_dict[col_name] = self.serialize_value(row[i])

            vertex_id = self.generate_unique_id(
                row_dict["empresa"],
                row_dict["cuenta"],
                row_dict["fecha"]
            )

            # Construimos la entrada SOLO con id y structData
            entry = {
                "id": vertex_id,
                "structData": row_dict
            }

            jsonl_buffer += json.dumps(entry, ensure_ascii=False) + "\n"
            count += 1

        logger.info(f"✅ Subiendo {count} registros a Cloud Storage...")
        self.upload_to_gcs(jsonl_buffer)

        cursor.close()
        self.conn.close()

    def upload_to_gcs(self, content):
        try:
            client = storage.Client(project=settings.PROJECT_ID)
            bucket = client.bucket(self.bucket_name)
            blob = bucket.blob(self.output_filename)
            # Sobrescribimos el archivo viejo
            blob.upload_from_string(content, content_type="application/jsonl")
            logger.info(f"🎉 ÉXITO: Archivo actualizado en gs://{self.bucket_name}/{self.output_filename}")
        except Exception as e:
            logger.error(f"❌ Error subiendo a GCS: {e}")


if __name__ == "__main__":
    exporter = FinancialExporter()
    exporter.run()