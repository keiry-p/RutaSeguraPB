
from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class Prediccion(Base):
    __tablename__ = "predicciones"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    municipio: Mapped[int] = mapped_column(Integer)
    mes: Mapped[int] = mapped_column(Integer)
    hora: Mapped[int] = mapped_column(Integer)

    dia_semana: Mapped[str] = mapped_column(String(20))
    zona_urbana: Mapped[str] = mapped_column(String(100))
    zona_suburbana: Mapped[str] = mapped_column(String(100))
    tipo_accidente: Mapped[str] = mapped_column(String(150))

    clasificacion_estimada: Mapped[str] = mapped_column(
        String(30)
    )

    modelo: Mapped[str] = mapped_column(
        String(50),
        default="Random Forest"
    )

    fecha_consulta: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )
