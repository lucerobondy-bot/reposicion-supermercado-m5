"""
PASO 1 - Recortar la base real M5 (Walmart, Kaggle)
Se queda con UNA tienda, solo alimentos y los últimos 12 meses.

Antes de ejecutar, coloca en  datos/crudos/  estos 3 archivos de Kaggle:
    sales_train_evaluation.csv   sell_prices.csv   calendar.csv

Ejecutar:   pip install pandas
            python 01_recortar_m5.py
"""
from pathlib import Path
import sys
import pandas as pd

TIENDA = "CA_1"        # puedes cambiarla: CA_1..CA_4, TX_1..TX_3, WI_1..WI_3
CATEGORIA = "FOODS"
MESES = 12

AQUI = Path(__file__).resolve().parent
# funciona si el script está dentro de "scripts" o junto a la carpeta "datos"
BASE = (AQUI.parent if AQUI.name == "scripts" else AQUI) / "datos"
CRUDOS = BASE / "crudos"

# 1. Comprobar que los archivos y las columnas son los esperados
ESPERADO = {
    "sales_train_evaluation.csv": ["item_id", "dept_id", "cat_id", "store_id"],
    "sell_prices.csv": ["store_id", "item_id", "wm_yr_wk", "sell_price"],
    "calendar.csv": ["date", "d", "wm_yr_wk", "event_name_1"],
}
for archivo, columnas in ESPERADO.items():
    ruta = CRUDOS / archivo
    if not ruta.exists():
        sys.exit(f"FALTA el archivo: {ruta}")
    faltan = set(columnas) - set(pd.read_csv(ruta, nrows=0).columns)
    if faltan:
        sys.exit(f"En {archivo} no están estas columnas: {sorted(faltan)}")
print("1/4 Archivos y columnas: OK")

# 2. Elegir los días de los últimos 12 meses que tienen ventas
calendario = pd.read_csv(CRUDOS / "calendar.csv", parse_dates=["date"])
encabezado = pd.read_csv(CRUDOS / "sales_train_evaluation.csv", nrows=0).columns
con_ventas = calendario[calendario["d"].isin(encabezado)]
fin = con_ventas["date"].max()
inicio = fin - pd.DateOffset(months=MESES) + pd.Timedelta(days=1)
dias = con_ventas[con_ventas["date"].between(inicio, fin)]
print(f"2/4 Periodo: {inicio.date()} a {fin.date()} ({len(dias)} días)")

# 3. Leer solo esas columnas, filtrar y pasar los días de columnas a filas
claves = ["item_id", "dept_id", "cat_id", "store_id"]
ventas = pd.read_csv(CRUDOS / "sales_train_evaluation.csv",
                     usecols=claves + dias["d"].tolist())
ventas = ventas[(ventas["store_id"] == TIENDA) & (ventas["cat_id"] == CATEGORIA)]
if ventas.empty:
    sys.exit("No hay filas: revisa TIENDA y CATEGORIA.")
total_original = int(ventas[dias["d"].tolist()].sum().sum())
ventas = ventas.melt(id_vars=claves, var_name="d", value_name="unidades")
print(f"3/4 Productos: {ventas['item_id'].nunique():,}  filas: {len(ventas):,}")

# 4. Agregar fecha, evento y precio de la semana
filas = len(ventas)
ventas = ventas.merge(dias[["d", "date", "wm_yr_wk", "event_name_1"]],
                      on="d", how="left", validate="many_to_one")
precios = pd.read_csv(CRUDOS / "sell_prices.csv")
precios = precios[precios["store_id"] == TIENDA]
ventas = ventas.merge(precios, on=["store_id", "item_id", "wm_yr_wk"],
                      how="left", validate="many_to_one")

# Controles: las uniones no deben crear filas ni cambiar las unidades
assert len(ventas) == filas, "La unión duplicó filas"
assert ventas["unidades"].sum() == total_original, "Cambió el total de unidades"

ventas = (ventas.rename(columns={"date": "fecha", "event_name_1": "evento",
                                 "sell_price": "precio"})
          .drop(columns=["d", "wm_yr_wk"])
          .sort_values(["item_id", "fecha"]))
salida = BASE / "m5_recorte.zip"
ventas.to_csv(salida, index=False,
              compression={"method": "zip", "archive_name": "m5_recorte.csv"})
print(f"4/4 Unidades: {total_original:,}  filas sin precio: {ventas['precio'].isna().sum():,}")
print(f"LISTO -> {salida} ({salida.stat().st_size / 1e6:.1f} MB)")
