from sqlalchemy import Column, Integer, String, Boolean, Date, Numeric, ForeignKey, create_engine
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class DimDocumentos(Base):
    __tablename__ = 'dim_documentos'
    __table_args__ = {'schema': 'rag'}

    id_pdf_origen = Column(String, primary_key=True) # Assuming this or combination is PK
    codigo_emisor = Column(String)
    nombre_archivo = Column(String)
    tipo_documento = Column(String)
    version = Column(Integer)
    es_vigente = Column(Boolean)
    ruta_gcs = Column(String)

class DimSectores(Base):
    __tablename__ = 'dim_sectores'
    __table_args__ = {'schema': 'bbrr_eeff'}

    id_sector = Column(Integer, primary_key=True)
    nombre_sector = Column(String)

class DimEmpresas(Base):
    __tablename__ = 'dim_empresas'
    __table_args__ = {'schema': 'bbrr_eeff'}

    id_empresa = Column(Integer, primary_key=True)
    codigo_empresa = Column(String)
    id_sector = Column(Integer, ForeignKey('bbrr_eeff.dim_sectores.id_sector'))

    sector = relationship("DimSectores")

class DimCuentas(Base):
    __tablename__ = 'dim_cuentas'
    __table_args__ = {'schema': 'bbrr_eeff'}

    id_cuenta = Column(Integer, primary_key=True)
    codigo_cuenta = Column(String)
    nombre_cuenta = Column(String)
    id_sector = Column(Integer, ForeignKey('bbrr_eeff.dim_sectores.id_sector'))

    sector = relationship("DimSectores")

class FactBalances(Base):
    __tablename__ = 'fact_balances'
    __table_args__ = {'schema': 'bbrr_eeff'}

    id_empresa = Column(Integer, ForeignKey('bbrr_eeff.dim_empresas.id_empresa'), primary_key=True)
    id_cuenta = Column(Integer, ForeignKey('bbrr_eeff.dim_cuentas.id_cuenta'), primary_key=True)
    fecha_reporte = Column(Date, primary_key=True)
    valor = Column(Numeric)

    empresa = relationship("DimEmpresas")
    cuenta = relationship("DimCuentas")

class StagingBalances(Base):
    __tablename__ = 'staging_balances'
    # schema public is default

    Sector = Column(String)
    Codigo_Empresa = Column(String)
    Codigo_Cuenta = Column(String)
    Nombre_Cuenta = Column(String)
    Fecha_Reporte = Column(Date)
    Valor = Column(Numeric)
    # No obvious PK in staging, maybe a composite or just a heap.
    # Adding a dummy PK for ORM if needed, but eralchemy might not strictly require it.
    # Let's assume there is one for representation.
    dummy_id = Column(Integer, primary_key=True)
