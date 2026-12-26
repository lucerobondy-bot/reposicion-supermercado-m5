# Modelo y medidas DAX

**Relaciones:** `Productos[item_id]` 1 a varios `Ventas[item_id]`; `Calendario[Date]` 1 a varios `Ventas[fecha]`. `Escenario` no se relaciona: solo sirve para elegir los días de espera.

## Tablas calculadas
```
Calendario = ADDCOLUMNS(CALENDAR(DATE(2015,5,23), DATE(2016,5,22)), "Mes", YEAR([Date]) & "-" & FORMAT(MONTH([Date]), "00"), "NumDia", WEEKDAY([Date], 2), "Dia", FORMAT([Date], "dddd", "es-ES"))

Escenario = DATATABLE("Dias de espera", INTEGER, {{3}, {7}, {14}})
```

## Medidas
```
Ingreso total = SUM(Ventas[ingreso])

Unidades totales = SUM(Ventas[unidades])

Cantidad de productos = COUNTROWS(Productos)

% del ingreso = DIVIDE([Ingreso total], CALCULATE([Ingreso total], ALL(Productos[abc])))

% de productos = DIVIDE([Cantidad de productos], CALCULATE([Cantidad de productos], ALL(Productos[abc])))

Con posible quiebre = CALCULATE(COUNTROWS(Productos), Productos[dias_posible_quiebre] > 0)

Punto de reorden = SWITCH(SELECTEDVALUE(Escenario[Dias de espera], 7), 3, SUM(Productos[reorden_corregido_3d]), 7, SUM(Productos[reorden_corregido_7d]), 14, SUM(Productos[reorden_corregido_14d]))
```
