
from pathlib import Path
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.colors as colors
import numpy as np

BASE = Path(__file__).resolve().parent.parent

entrada = BASE / "data" / "geo" / "puebla_accidentes_municipios.geojson"
salida = BASE / "frontend" / "assets" / "mapa_puebla.png"

geo = gpd.read_file(entrada)

geo["total_accidentes"] = geo["total_accidentes"].astype(float)
geo["valor_color"] = np.log1p(geo["total_accidentes"])

fig, ax = plt.subplots(figsize=(8, 8), dpi=180)

fig.patch.set_alpha(0)
ax.set_facecolor("none")

geo.plot(
    column="valor_color",
    cmap="YlOrRd",
    linewidth=0.45,
    edgecolor="#eeeeee",
    missing_kwds={"color": "#969696"},
    ax=ax,
)

ax.set_axis_off()
ax.set_aspect("equal")

plt.tight_layout(pad=0.2)

salida.parent.mkdir(parents=True, exist_ok=True)

plt.savefig(
    salida,
    transparent=True,
    bbox_inches="tight",
    pad_inches=0.1,
)

plt.close()

print(f"Mapa creado correctamente: {salida}")
