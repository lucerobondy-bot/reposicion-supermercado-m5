"""
PASO 2 - Limpieza y análisis de la base real M5 (Walmart, tienda CA_1, alimentos)

REAL:      unidades vendidas, precios, fechas.
SUPUESTO:  lead time y nivel de servicio (la base no los trae).
NO EXISTE: stock actual. Por eso no se calcula rotación ni qué pedir hoy.

Ejecutar después del paso 1:   python 02_analisis.py
"""
from pathlib import Path
import numpy as np
import pandas as pd

# ------------------------------------------------------------------
# SUPUESTOS: cámbialos aquí
# ------------------------------------------------------------------
LEAD_TIMES = [3, 7, 14]        # días entre pedir y recibir (escenarios)
LEAD_BASE = 7                  # escenario principal
SERVICIO = {"A": 0.98, "B": 0.95, "C": 0.90}   # nivel de servicio por clase
Z = {"A": 2.054, "B": 1.645, "C": 1.282}       # valor Z de cada nivel
CORTE_A, CORTE_B = 0.80, 0.95  # ABC: 80 % y 95 % del ingreso acumulado
CV_X, CV_Y = 0.50, 1.00        # XYZ: límites de variación semanal
FRECUENCIA_MIN, RACHA_MIN = 0.85, 5   # regla de "posible quiebre"
DIAS_RECIENTES = 56            # 8 semanas, para detectar cambios de ritmo

AQUI = Path(__file__).resolve().parent
# funciona si el script está dentro de "scripts" o junto a la carpeta "datos"
BASE = (AQUI.parent if AQUI.name == "scripts" else AQUI) / "datos"
SALIDA = BASE / "procesados"
SALIDA.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------------
# 1. CARGAR Y VALIDAR
# ------------------------------------------------------------------
df = pd.read_csv(BASE / "m5_recorte.zip", parse_dates=["fecha"])
n_prod, n_dias = df["item_id"].nunique(), df["fecha"].nunique()
print("1. VALIDACIÓN")
print(f"   Filas: {len(df):,} | productos: {n_prod:,} | días: {n_dias}")
print(f"   Duplicados (producto + fecha): {df.duplicated(['item_id', 'fecha']).sum()}")
print(f"   Unidades negativas: {(df['unidades'] < 0).sum()}")
print(f"   Filas que faltan en el calendario: {n_prod * n_dias - len(df)}")
print(f"   Filas sin precio: {df['precio'].isna().sum():,} "
      f"(unidades vendidas en ellas: {df.loc[df['precio'].isna(), 'unidades'].sum()})")

# ------------------------------------------------------------------
# 2. LIMPIAR: quitar los ceros que NO significan "nadie quiso comprar"
# ------------------------------------------------------------------
# a) Días en que TODA la tienda vendió 0: estaba cerrada
venta_tienda = df.groupby("fecha")["unidades"].sum()
cerrados = venta_tienda[venta_tienda == 0].index
# b) Semanas sin precio: el producto no estaba a la venta
limpio = df[~df["fecha"].isin(cerrados) & df["precio"].notna()].copy()
limpio = limpio.sort_values(["item_id", "fecha"])
limpio["ingreso"] = limpio["unidades"] * limpio["precio"]
assert limpio["unidades"].sum() == df["unidades"].sum(), "Se perdieron ventas"
print("\n2. LIMPIEZA")
print(f"   Días con la tienda cerrada: {[str(f.date()) for f in cerrados]}")
print(f"   Filas quitadas: {len(df) - len(limpio):,} | filas finales: {len(limpio):,}")

# c) Posibles quiebres: productos que venden casi a diario y de pronto
#    pasan varios días seguidos en cero
limpio["en_cero"] = limpio["unidades"] == 0
frecuencia = 1 - limpio.groupby("item_id")["en_cero"].transform("mean")
# cada vez que cambia entre "vendió" y "no vendió" empieza una racha nueva
cambia = limpio["en_cero"] != limpio.groupby("item_id")["en_cero"].shift()
limpio["racha"] = cambia.cumsum()
largo = limpio.groupby("racha")["en_cero"].transform("size")
limpio["posible_quiebre"] = (limpio["en_cero"] & (largo >= RACHA_MIN)
                             & (frecuencia >= FRECUENCIA_MIN))

# ------------------------------------------------------------------
# 3. RESUMEN POR PRODUCTO
# ------------------------------------------------------------------
prod = limpio.groupby(["item_id", "dept_id"]).agg(
    dias_a_la_venta=("fecha", "size"),
    unidades=("unidades", "sum"),
    ingreso=("ingreso", "sum"),
    pct_dias_con_venta=("en_cero", lambda x: 1 - x.mean()),
    dias_posible_quiebre=("posible_quiebre", "sum"),
).reset_index().set_index("item_id")
prod["precio_promedio"] = prod["ingreso"] / prod["unidades"]

# La demanda diaria se mide sin los días de posible quiebre, porque en esos
# días la venta fue 0 pero quizá los clientes sí querían comprar.
con_stock = limpio[~limpio["posible_quiebre"]]
demanda = con_stock.groupby("item_id")["unidades"]
prod["demanda_diaria"] = demanda.mean()        # reemplaza a la rotación
prod["desv_diaria"] = demanda.std()

# Ritmo reciente frente al del año
ultimo = limpio["fecha"].max()
reciente = limpio[limpio["fecha"] > ultimo - pd.Timedelta(days=DIAS_RECIENTES)]
prod["demanda_8_semanas"] = reciente.groupby("item_id")["unidades"].mean()
prod["cambio_reciente"] = prod["demanda_8_semanas"] / prod["demanda_diaria"] - 1

# ------------------------------------------------------------------
# 4. ABC (cuánto ingreso aporta) y XYZ (qué tan irregular es)
# ------------------------------------------------------------------
# Si dos productos empatan en ingreso, decide el código. Sin esta regla, cada
# versión de pandas podía ordenar el empate distinto y cambiar la clase ABC.
prod["ingreso"] = prod["ingreso"].round(2)
prod = prod.reset_index().sort_values(["ingreso", "item_id"],
                                      ascending=[False, True]).set_index("item_id")
prod["pct_ingreso"] = prod["ingreso"] / prod["ingreso"].sum()
prod["pct_acumulado"] = prod["pct_ingreso"].cumsum()
antes = prod["pct_acumulado"] - prod["pct_ingreso"]   # acumulado sin incluirse
prod["abc"] = np.select([antes < CORTE_A, antes < CORTE_B], ["A", "B"], "C")

# Variación semanal: por semana y no por día, para que el fin de semana no
# parezca irregularidad. Solo semanas completas.
semana = (limpio["fecha"] - df["fecha"].min()).dt.days // 7
completas = limpio[semana < n_dias // 7].assign(semana=semana)
por_semana = completas.groupby(["item_id", "semana"])["unidades"].sum()
prod["cv_semanal"] = (por_semana.groupby("item_id").std()
                      / por_semana.groupby("item_id").mean())
prod["xyz"] = np.select([prod["cv_semanal"] <= CV_X, prod["cv_semanal"] <= CV_Y],
                        ["X", "Y"], "Z")

# ------------------------------------------------------------------
# 5. STOCK DE SEGURIDAD Y PUNTO DE REORDEN (usan supuestos)
# ------------------------------------------------------------------
# stock de seguridad = Z * desviación diaria * raíz(lead time)
# punto de reorden   = demanda diaria * lead time + stock de seguridad
prod["nivel_servicio"] = prod["abc"].map(SERVICIO)
prod["z"] = prod["abc"].map(Z)
for lt in LEAD_TIMES:
    ss = prod["z"] * prod["desv_diaria"] * np.sqrt(lt)
    prod[f"stock_seguridad_{lt}d"] = np.ceil(ss).astype(int)
    prod[f"punto_reorden_{lt}d"] = np.ceil(
        prod["demanda_diaria"] * lt + ss).astype(int)

# Versión CORREGIDA: en vez de multiplicar por raíz(lead time), mide cuánto
# varió de verdad la venta sumada de 3, 7 o 14 días seguidos. Así incluye las
# rachas de días altos, que la fórmula clásica ignora.
# (las sumas que tocan un posible quiebre se descartan)
serie = limpio.set_index("item_id")
serie["venta"] = serie["unidades"].where(~serie["posible_quiebre"])
sumas = {lt: serie.groupby(level=0)["venta"].rolling(lt).sum().dropna().droplevel(0)
         for lt in LEAD_TIMES}
for lt in LEAD_TIMES:
    prod[f"desv_suma_{lt}d"] = sumas[lt].groupby(level=0).std()
    prod[f"reorden_corregido_{lt}d"] = np.ceil(
        prod["demanda_diaria"] * lt + prod["z"] * prod[f"desv_suma_{lt}d"]).astype(int)

# ------------------------------------------------------------------
# 6. PRIORIDAD DE VIGILANCIA (regla simple, sin puntajes ocultos)
# ------------------------------------------------------------------
irregular = (prod["xyz"] != "X") | (prod["dias_posible_quiebre"] > 0)
prod["prioridad"] = np.select(
    [(prod["abc"] == "A") & irregular, prod["abc"] == "A",
     (prod["abc"] == "B") & irregular],
    ["1 - Alta", "2 - Media", "3 - Baja"], "4 - Mínima")
prod["revisar"] = np.select(
    [prod["demanda_8_semanas"] == 0, prod["cambio_reciente"] <= -0.5,
     prod["cambio_reciente"] >= 0.5],
    ["Sin ventas en 8 semanas", "Cayó 50 % o más", "Subió 50 % o más"], "")
prod = prod.reset_index().sort_values(["prioridad", "ingreso", "item_id"],
                                      ascending=[True, False, True]).set_index("item_id")

# ------------------------------------------------------------------
# 7. COMPROBAR EL PUNTO DE REORDEN CON LA HISTORIA
# ------------------------------------------------------------------
# ¿En qué % de los periodos de 7 días la venta real fue <= punto de reorden?
reales = sumas[LEAD_BASE]
for nombre, columna in [("clasica", f"punto_reorden_{LEAD_BASE}d"),
                        ("corregida", f"reorden_corregido_{LEAD_BASE}d")]:
    cubierto = reales <= reales.index.map(prod[columna])
    prod[f"cobertura_{nombre}_7d"] = cubierto.groupby(level=0).mean()

# ------------------------------------------------------------------
# 8. GUARDAR Y MOSTRAR
# ------------------------------------------------------------------
prod.round(6).to_csv(SALIDA / "analisis_productos.csv", encoding="utf-8-sig")
limpio.drop(columns=["racha", "cat_id"]).to_csv(
    SALIDA / "ventas_limpias.zip", index=False,
    compression={"method": "zip", "archive_name": "ventas_limpias.csv"})

# Resumen por mes y producto: alimenta las tablas dinámicas de Excel
mensual = (limpio.assign(mes=limpio["fecha"].dt.strftime("%Y-%m"))
           .groupby(["mes", "item_id", "dept_id"], as_index=False)[["unidades", "ingreso"]]
           .sum().round(2))
mensual["abc"] = mensual["item_id"].map(prod["abc"])
mensual.to_csv(SALIDA / "ventas_mensuales.csv", index=False, encoding="utf-8-sig")

print("\n3. RESULTADOS")
print(f"   Unidades: {prod['unidades'].sum():,} | ingreso: US$ {prod['ingreso'].sum():,.2f}")
tabla = prod.groupby("abc").agg(productos=("ingreso", "size"), ingreso=("ingreso", "sum"),
                                cobertura_clasica=("cobertura_clasica_7d", "mean"),
                                cobertura_corregida=("cobertura_corregida_7d", "mean"))
tabla["% productos"] = 100 * tabla["productos"] / len(prod)
tabla["% ingreso"] = 100 * tabla["ingreso"] / tabla["ingreso"].sum()
print(tabla.round(3).to_string())
print("\n   Productos por clase ABC y XYZ:")
print(pd.crosstab(prod["abc"], prod["xyz"]).to_string())
print("\n   Prioridad:"); print(prod["prioridad"].value_counts().sort_index().to_string())
print("\n   Revisar:"); print(prod.loc[prod["revisar"] != "", "revisar"].value_counts().to_string())
print(f"\n   Productos con posible quiebre: {(prod['dias_posible_quiebre'] > 0).sum()} "
      f"({prod['dias_posible_quiebre'].sum()} días)")
print("\n   Primeros 10 por vigilar:")
print(prod.head(10)[["abc", "xyz", "ingreso", "demanda_diaria", "stock_seguridad_7d",
                     "punto_reorden_7d", "dias_posible_quiebre", "revisar"]].round(2).to_string())
