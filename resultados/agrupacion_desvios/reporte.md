# Informe de análisis: agrupacion_desvios

- Filas válidas en el CSV: **36,315**
- Ejecuciones identificadas: **27**
- Pasos registrados por ejecución: **mínimo 1345, mediana 1345, máximo 1345**
- Ejecuciones que alcanzan el horizonte configurado: **27/27**

## Criterios de interpretación

- Los resultados finales se calculan con la última observación de cada ejecución.
- Los indicadores temporales se calculan usando todos los pasos disponibles de cada ejecución.
- `puestos-fisicamente-ocupados`, `puestos-por-mochila` y `puestos-reservados` se mantienen separados.
- `flujo-a-agora` y `flujo-a-biblioteca` se interpretan como movimientos acumulados, no como ocupación.
- `rechazos-acumulados` y `tasa-rechazo` respetan el reporter del modelo; no se equiparan con salidas normales o evacuación por cierre.
- Los intervalos y pruebas entre escenarios dependen de que existan repeticiones independientes.

## Cómo se interpretan los indicadores del modelo

- El modelo representa 480 puestos: 200 en Ágora y 60, 80, 80, 30 y 30 en los pisos 1 a 5.
- En piso 3, los 36 patches grupales forman seis cuartos de seis plazas; si no cabe el grupo completo, sus integrantes pueden recurrir a los 44 escritorios individuales.
- En Ágora se intenta ubicar al grupo en un mismo sector. Si la asignación grupal no se logra, el procedimiento continúa con la búsqueda individual.
- `count turtles with [en-grupo?]` cuenta integrantes que pertenecen a grupos, no el número de grupos.
- La probabilidad efectiva de agrupación recibe un incremento de 0.15 para los objetivos del piso 3 y del Ágora (con tope 1.0). Por ello, `prob-en-grupo` es la probabilidad base.
- Los reporters de ruido promedian los patches de cada piso; el ruido también se asigna a los patches de circulación.
- `puestos-reservados` representa destinos reservados durante el tránsito. No se suma a `puestos-usados-total`, que en el modelo es ocupación física más puestos con mochila.
- `usuarios-en-cierre` corresponde al último cierre registrado; `total-usuarios-cierre` acumula los usuarios presentes en los cierres diarios.

## Cobertura de indicadores

- Indicadores previstos presentes: **16**
- Indicadores previstos ausentes: **0**

## Comparación de reglas de desvío

Kruskal-Wallis compara distribuciones entre reglas. Un resultado significativo indica que al menos una regla difiere; no identifica por sí solo cuál es mejor.

                                    metrica  estadistico_kruskal  p_value  epsilon_cuadrado  n_grupos_comparados  p_ajustado_holm
                         flujo-a-biblioteca            24.030428 0.000006          0.917934                    3         0.000024
                              flujo-a-agora            23.142857 0.000009          0.880952                    3         0.000028
                      total-usuarios-cierre            18.505649 0.000096          0.687735                    3         0.000192
                             total-llegadas             1.555556 0.459426          0.000000                    3         0.459426
                              count turtles                  NaN      NaN          0.000000                    3              NaN
             count turtles with [en-grupo?]                  NaN      NaN          0.000000                    3              NaN
   count turtles with [estado = "buscando"]                  NaN      NaN          0.000000                    3              NaN
    count turtles with [estado = "ocupado"]                  NaN      NaN          0.000000                    3              NaN
count turtles with [estado = "en_transito"]                  NaN      NaN          0.000000                    3              NaN
                           ocupacion-piso-0                  NaN      NaN          0.000000                    3              NaN
                           ocupacion-piso-1                  NaN      NaN          0.000000                    3              NaN
                           ocupacion-piso-2                  NaN      NaN          0.000000                    3              NaN
                           ocupacion-piso-3                  NaN      NaN          0.000000                    3              NaN
                        rechazos-acumulados                  NaN      NaN          0.000000                    3              NaN
                               tasa-rechazo                  NaN      NaN          0.000000                    3              NaN

### Comparaciones por pares entre reglas

Mann-Whitney compara dos reglas a la vez; los valores p se corrigen con Holm por indicador.

                                 metrica          regla_a    regla_b  mediana_a  mediana_b  diferencia_mediana_b_menos_a  rank_biserial_a_vs_b  p_value  n_a  n_b  p_ajustado_holm_por_metrica
                      flujo-a-biblioteca otro-piso-biblio ir-a-agora     2266.0     6991.0                        4725.0             -1.000000 0.000409    9    9                     0.000479
                      flujo-a-biblioteca otro-piso-biblio      salir     2266.0        0.0                       -2266.0              1.000000 0.000160    9    9                     0.000479
                      flujo-a-biblioteca       ir-a-agora      salir     6991.0        0.0                       -6991.0              1.000000 0.000161    9    9                     0.000479
                           flujo-a-agora otro-piso-biblio ir-a-agora     4621.0    10935.0                        6314.0             -1.000000 0.000412    9    9                     0.001237
                           flujo-a-agora       ir-a-agora      salir    10935.0     4316.0                       -6619.0              1.000000 0.000412    9    9                     0.001237
                           flujo-a-agora otro-piso-biblio      salir     4621.0     4316.0                        -305.0              1.000000 0.000412    9    9                     0.001237
                   total-usuarios-cierre otro-piso-biblio      salir      562.0      468.0                         -94.0              1.000000 0.000412    9    9                     0.001237
                   total-usuarios-cierre       ir-a-agora      salir      587.0      468.0                        -119.0              1.000000 0.000412    9    9                     0.001237
                   total-usuarios-cierre otro-piso-biblio ir-a-agora      562.0      587.0                          25.0             -0.444444 0.122084    9    9                     0.122084
                          total-llegadas otro-piso-biblio      salir    17260.0    17243.0                         -17.0              0.308642 0.289315    9    9                     0.867944
                          total-llegadas otro-piso-biblio ir-a-agora    17260.0    17299.0                          39.0              0.209877 0.479929    9    9                     0.959857
                          total-llegadas       ir-a-agora      salir    17299.0    17243.0                         -56.0              0.209877 0.479929    9    9                     0.959857
                           count turtles otro-piso-biblio ir-a-agora        0.0        0.0                           0.0              0.000000      NaN    9    9                          NaN
                           count turtles otro-piso-biblio      salir        0.0        0.0                           0.0              0.000000      NaN    9    9                          NaN
                           count turtles       ir-a-agora      salir        0.0        0.0                           0.0              0.000000      NaN    9    9                          NaN
          count turtles with [en-grupo?] otro-piso-biblio ir-a-agora        0.0        0.0                           0.0              0.000000      NaN    9    9                          NaN
          count turtles with [en-grupo?] otro-piso-biblio      salir        0.0        0.0                           0.0              0.000000      NaN    9    9                          NaN
          count turtles with [en-grupo?]       ir-a-agora      salir        0.0        0.0                           0.0              0.000000      NaN    9    9                          NaN
count turtles with [estado = "buscando"] otro-piso-biblio ir-a-agora        0.0        0.0                           0.0              0.000000      NaN    9    9                          NaN
count turtles with [estado = "buscando"] otro-piso-biblio      salir        0.0        0.0                           0.0              0.000000      NaN    9    9                          NaN

## Relación con la probabilidad de agrupación

                                    metrica  spearman_rho  p_value  n  p_ajustado_holm
                              flujo-a-agora     -0.005824 0.977000 27              1.0
                         flujo-a-biblioteca      0.112754 0.575510 27              1.0
                             total-llegadas     -0.046590 0.817501 27              1.0
                      total-usuarios-cierre      0.090283 0.654268 27              1.0
                              count turtles           NaN      NaN 27              NaN
             count turtles with [en-grupo?]           NaN      NaN 27              NaN
   count turtles with [estado = "buscando"]           NaN      NaN 27              NaN
    count turtles with [estado = "ocupado"]           NaN      NaN 27              NaN
count turtles with [estado = "en_transito"]           NaN      NaN 27              NaN
                           ocupacion-piso-0           NaN      NaN 27              NaN
                           ocupacion-piso-1           NaN      NaN 27              NaN
                           ocupacion-piso-2           NaN      NaN 27              NaN
                           ocupacion-piso-3           NaN      NaN 27              NaN
                        rechazos-acumulados           NaN      NaN 27              NaN
                               tasa-rechazo           NaN      NaN 27              NaN

## Advertencias para la interpretación

1. Una media alta no es automáticamente mejor: debe interpretarse según el indicador. Por ejemplo, más ocupación puede significar uso eficiente, pero también saturación.
2. Una correlación no demuestra causalidad. La lectura causal debe apoyarse en el diseño experimental y en controles adecuados.
3. Si hay pocas repeticiones por combinación, los intervalos serán amplios y las pruebas tendrán poca potencia.
4. Las métricas acumuladas deben compararse al mismo horizonte temporal; ejecuciones incompletas pueden sesgar la comparación.
5. El CSV debe contener una fila por tick para que el análisis temporal represente toda la trayectoria.
6. Las medias temporales globales mezclan todas las condiciones del experimento; para comparar configuraciones se deben consultar las tablas temporales agrupadas por factores.
7. La media temporal global usa todo el horizonte, incluidos horarios cerrados, noches y fines de semana. Si el CSV contiene `horario-abierto?`, el programa calcula además medias, máximos y percentiles solo durante horas abiertas.
8. Los perfiles de trayectoria globales mezclan condiciones experimentales; utiliza los resúmenes temporales por factor para comparar escenarios.
