import psycopg2
from psycopg2 import extras
from src.config import settings


class DBManager:
    def __init__(self):
        self.db_config = {
            "host": settings.DB_HOST,
            "port": settings.DB_PORT,
            "dbname": settings.DB_NAME,
            "user": settings.DB_USER,
            "password": settings.DB_PASSWORD,
            "options": f"-c search_path={settings.DB_SCHEMA},public"
        }

    def get_connection(self):
        try:
            conn = psycopg2.connect(**self.db_config)
            return conn
        except psycopg2.Error as e:
            print(f"❌ Error conectando a PostgreSQL: {e}")
            raise

    def test_connection(self):
        try:
            conn = self.get_connection()
            with conn.cursor() as cur:
                cur.execute("SHOW search_path;")
                schema = cur.fetchone()[0]
                cur.execute("SELECT current_database();")
                db = cur.fetchone()[0]
                print(f"✅ Conectado a BD: '{db}' | Esquema activo: '{schema}'")
            conn.close()
            return True
        except Exception as e:
            print(f"❌ Falló la prueba de conexión: {e}")
            return False

    def insert_staging_data(self, data_list: list[dict]):
        if not data_list:
            return

        insert_query = """
            INSERT INTO staging_balances 
            ("Sector", "Codigo_Empresa", "Codigo_Cuenta", "Nombre_Cuenta", "Fecha_Reporte", "Valor")
            VALUES 
            (%(Sector)s, %(Codigo_Empresa)s, %(Codigo_Cuenta)s, %(Nombre_Cuenta)s, %(Fecha_Reporte)s, %(Valor)s);
        """

        conn = None
        try:
            conn = self.get_connection()
            with conn.cursor() as cur:
                extras.execute_batch(cur, insert_query, data_list)
            conn.commit()
            print(f"✅ Staging: Se insertaron {len(data_list)} registros en staging_balances.")

        except psycopg2.Error as e:
            if conn: conn.rollback()
            print(f"❌ Error insertando en Staging: {e}")
            raise
        finally:
            if conn: conn.close()

    def ejecutar_transformacion_final(self):
        """
        Ejecuta el ELT con corrección de duplicados por nombre de cuenta.
        """
        sql_transformacion = """
        -- 1. Dimensiones
        INSERT INTO dim_sectores (nombre_sector)
        SELECT DISTINCT "Sector" FROM staging_balances
        ON CONFLICT (nombre_sector) DO NOTHING;

        INSERT INTO dim_empresas (codigo_empresa, id_sector)
        SELECT DISTINCT s."Codigo_Empresa", sec.id_sector
        FROM staging_balances s
        JOIN dim_sectores sec ON s."Sector" = sec.nombre_sector
        ON CONFLICT (codigo_empresa, id_sector) DO NOTHING;

        INSERT INTO dim_cuentas (codigo_cuenta, nombre_cuenta, id_sector)
        SELECT DISTINCT s."Codigo_Cuenta", s."Nombre_Cuenta", sec.id_sector
        FROM staging_balances s
        JOIN dim_sectores sec ON s."Sector" = sec.nombre_sector
        ON CONFLICT (codigo_cuenta, nombre_cuenta, id_sector) DO NOTHING;

        -- 2. Limpieza de datos previos (Idempotencia)
        DELETE FROM fact_balances f
        USING staging_balances s, dim_empresas e, dim_sectores sec
        WHERE f.id_empresa = e.id_empresa
          AND e.codigo_empresa = s."Codigo_Empresa"
          AND e.id_sector = sec.id_sector
          AND sec.nombre_sector = s."Sector"
          AND f.fecha_reporte = s."Fecha_Reporte";

        -- 3. Inserción de Hechos (CORREGIDA)
        INSERT INTO fact_balances (id_empresa, id_cuenta, fecha_reporte, valor)
        SELECT
            e.id_empresa, 
            c.id_cuenta, 
            s."Fecha_Reporte", 
            COALESCE(s."Valor", 0)
        FROM staging_balances s
        JOIN dim_sectores sec ON s."Sector" = sec.nombre_sector
        JOIN dim_empresas e ON s."Codigo_Empresa" = e.codigo_empresa AND e.id_sector = sec.id_sector
        -- AQUÍ ESTABA EL ERROR: Agregamos la condición del código
        JOIN dim_cuentas c ON s."Nombre_Cuenta" = c.nombre_cuenta 
                           AND s."Codigo_Cuenta" = c.codigo_cuenta  -- <--- ESTO EVITA LA DUPLICIDAD
                           AND c.id_sector = sec.id_sector;

        -- 4. Limpiar Staging
        TRUNCATE TABLE staging_balances;
        """

        conn = None
        try:
            print("⚙️ Ejecutando transformación SQL (Con Join Corregido)...")
            conn = self.get_connection()
            with conn.cursor() as cur:
                cur.execute(sql_transformacion)
            conn.commit()
            print("✅ Datos integrados correctamente sin duplicados.")

        except psycopg2.Error as e:
            if conn: conn.rollback()
            print(f"❌ Error en SQL: {e}")
            raise
        finally:
            if conn: conn.close()