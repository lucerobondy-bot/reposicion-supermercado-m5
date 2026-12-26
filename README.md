# ¿Qué productos vigilar primero para evitar quiebres de stock?

Análisis de ventas y reposición de un supermercado con **Python, Excel y Power BI**, sobre ventas reales de Walmart (base M5).

![Tablero en Power BI](imagenes/tablero.png)

## El problema
Un supermercado no puede vigilar todos sus productos con la misma atención. Este proyecto ordena 1437 alimentos de una tienda por su importancia y calcula con qué nivel de stock convendría volver a pedir cada uno.

## Datos
- **Fuente:** [M5 Forecasting - Accuracy, Kaggle](https://www.kaggle.com/c/m5-forecasting-accuracy).
- **Alcance:** tienda CA_1, categoría FOODS, del 23/05/2015 al 22/05/2016.
- **Tamaño:** 1 066 412 unidades y US$ 2 838 682 de ingreso.
- Las reglas de Kaggle no permiten redistribuir la base. Por eso aquí no están los datos, ni el Excel ni el archivo de Power BI, que los contienen.

| Real | Supuesto | No existe en la base |
|---|---|---|
| Unidades, precios y fechas | Días de espera del pedido (3, 7 o 14) y nivel de servicio (A 98 %, B 95 %, C 90 %) | Stock, costos y proveedores |

## Qué se hizo
1. **Python (pandas):** validación, limpieza, clasificación ABC y XYZ, detección de posibles quiebres, stock de seguridad y punto de reorden.
2. **Excel:** modelo con fórmulas, supuestos editables, alertas, tablas dinámicas y una consulta de Power Query que resume 523 116 filas por día.
3. **Power BI:** modelo de datos, medidas DAX y tablero con filtros.
4. **Control:** Python, Excel y Power BI dan los mismos totales.

## Hallazgos
1. **El ingreso está repartido.** 612 productos (43 %) generan el 80 %. No se cumple el típico 80/20, así que vigilar unos pocos productos no alcanza.
2. **39 productos tuvieron posibles quiebres.** La regla solo puede evaluar a los 142 productos que venden casi a diario; 39 de ellos (27 %) pasaron 5 días o más seguidos sin ventas. Suman 577 días y 17 productos acumularon 14 días o más. La base no confirma la causa.
3. **La fórmula clásica se queda corta.** Para 7 días de espera, el punto de reorden clásico cubrió el 94,1 % de los periodos en los productos A, frente a una meta de 98 %. Al medir la variación real de la venta sumada de 7 días, cubrió el 97,9 %, con puntos de reorden 19 % más altos en total para esa clase.

## Recomendaciones
1. Empezar por los 331 productos de prioridad alta, que generan el 40 % del ingreso, de mayor a menor venta.
2. Revisar con la tienda los 39 posibles quiebres antes de comprar más: pudo ser falta de stock, un retiro temporal u otra causa.
3. Medir los días de espera reales de cada proveedor. Pasar de 7 a 14 días sube el punto de reorden total 84 %, así que es el supuesto que más conviene confirmar.

## Límites
- Sin stock ni costos no se puede calcular la rotación, el sobrestock ni el ahorro.
- El punto de reorden se comprobó con el mismo año usado para calcularlo; con datos nuevos podría cubrir menos.
- Son datos de 2015-2016 de una tienda de Estados Unidos: no representan al mercado peruano.

## Cómo reproducirlo
1. Descarga de Kaggle `sales_train_evaluation.csv`, `sell_prices.csv` y `calendar.csv`, y colócalos en `datos/crudos/`.
2. Ejecuta:
```
pip install -r requirements.txt
python scripts/01_recortar_m5.py
python scripts/02_analisis.py
```
Los resultados quedan en `datos/procesados/`. Las fórmulas del tablero están en [`powerbi/medidas_dax.md`](powerbi/medidas_dax.md).

## Autora
Lucero Bondy, estudiante de Ingeniería Industrial, Universidad Nacional de Ingeniería (Perú).
