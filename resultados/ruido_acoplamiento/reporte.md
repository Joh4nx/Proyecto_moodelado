# Informe de análisis: ruido_acoplamiento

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

- Indicadores previstos presentes: **36**
- Indicadores previstos ausentes: **2**
- Ausentes: `puestos-usados-total`, `ticks`

## Efectos principales (comparación nivel bajo vs. alto)

La diferencia se define como media del nivel alto menos media del nivel bajo. Hedges g estandariza la magnitud.

                   factor               metrica nivel_bajo nivel_alto  diferencia_alto_menos_bajo  hedges_g  p_ajustado_holm_por_metrica
         ruido-agora-base  ruido-promedio-agora         30         70                   40.000000       NaN                 0.000000e+00
         ruido-agora-base    flujo-a-biblioteca         30         70                 1745.555556 23.550599                 4.707616e-17
acople-ruido-agora-biblio total-usuarios-cierre          0        0.5                 -134.777778 -3.618841                 1.731318e-06
acople-ruido-agora-biblio ruido-promedio-piso-5          0        0.5                    3.750000  3.888079                 4.913682e-05
acople-ruido-agora-biblio ruido-promedio-piso-4          0        0.5                    7.500000  3.888079                 4.913682e-05
acople-ruido-agora-biblio ruido-promedio-piso-1          0        0.5                   25.000000  3.888079                 4.913682e-05
acople-ruido-agora-biblio ruido-promedio-piso-2          0        0.5                   17.500000  3.888079                 4.913682e-05
acople-ruido-agora-biblio ruido-promedio-piso-3          0        0.5                   12.500000  3.888079                 4.913682e-05
         ruido-agora-base ruido-promedio-piso-2         30         70                    7.000000  0.816848                 9.653737e-02
         ruido-agora-base ruido-promedio-piso-3         30         70                    5.000000  0.816848                 9.653737e-02
         ruido-agora-base ruido-promedio-piso-5         30         70                    1.500000  0.816848                 9.653737e-02
         ruido-agora-base ruido-promedio-piso-1         30         70                   10.000000  0.816848                 9.653737e-02
         ruido-agora-base ruido-promedio-piso-4         30         70                    3.000000  0.816848                 9.653737e-02
         ruido-agora-base         flujo-a-agora         30         70                   63.777778  0.676886                 2.339469e-01
acople-ruido-agora-biblio         flujo-a-agora          0        0.5                   65.000000  0.744108                 2.339469e-01

## Modelo factorial e interacciones

Modelo exploratorio con efectos principales e interacciones de dos factores. Para factores numéricos con más de dos niveles también estima términos cuadráticos. Los coeficientes usan factores codificados en una escala común; no son cambios por unidad original.

              metrica                                      termino   coeficiente  p_ajustado_holm_por_metrica  r2_ajustado
 ruido-promedio-agora                             ruido-agora-base  2.000000e+01                 0.000000e+00     1.000000
ruido-promedio-piso-1                    acople-ruido-agora-biblio  1.250000e+01                 0.000000e+00     1.000000
ruido-promedio-piso-2                    acople-ruido-agora-biblio  8.750000e+00                 0.000000e+00     1.000000
ruido-promedio-piso-3                    acople-ruido-agora-biblio  6.250000e+00                 0.000000e+00     1.000000
ruido-promedio-piso-4                    acople-ruido-agora-biblio  3.750000e+00                 0.000000e+00     1.000000
ruido-promedio-piso-1                             ruido-agora-base  5.000000e+00                1.979209e-308     1.000000
ruido-promedio-piso-5                    acople-ruido-agora-biblio  1.875000e+00                1.238174e-307     1.000000
ruido-promedio-piso-1 ruido-agora-base * acople-ruido-agora-biblio  5.000000e+00                1.048362e-306     1.000000
ruido-promedio-piso-2                             ruido-agora-base  3.500000e+00                8.103653e-305     1.000000
ruido-promedio-piso-3                             ruido-agora-base  2.500000e+00                4.940696e-304     1.000000
ruido-promedio-piso-2 ruido-agora-base * acople-ruido-agora-biblio  3.500000e+00                4.292401e-303     1.000000
ruido-promedio-piso-3 ruido-agora-base * acople-ruido-agora-biblio  2.500000e+00                2.617024e-302     1.000000
ruido-promedio-piso-4                             ruido-agora-base  1.500000e+00                1.549815e-300     1.000000
ruido-promedio-piso-5                             ruido-agora-base  7.500000e-01                2.252226e-299     1.000000
ruido-promedio-piso-4 ruido-agora-base * acople-ruido-agora-biblio  1.500000e+00                8.209170e-299     1.000000
ruido-promedio-piso-5 ruido-agora-base * acople-ruido-agora-biblio  7.500000e-01                1.192975e-297     1.000000
   flujo-a-biblioteca                             ruido-agora-base  8.727778e+02                 1.020383e-24     0.993496
total-usuarios-cierre                    acople-ruido-agora-biblio -6.738889e+01                 3.704403e-09     0.829940
ruido-promedio-piso-5                           ruido-agora-base^2 -5.773160e-15                 6.354094e-03     1.000000
total-usuarios-cierre ruido-agora-base * acople-ruido-agora-biblio -2.533333e+01                 1.564648e-02     0.829940

## Advertencias para la interpretación

1. Una media alta no es automáticamente mejor: debe interpretarse según el indicador. Por ejemplo, más ocupación puede significar uso eficiente, pero también saturación.
2. Una correlación no demuestra causalidad. La lectura causal debe apoyarse en el diseño experimental y en controles adecuados.
3. Si hay pocas repeticiones por combinación, los intervalos serán amplios y las pruebas tendrán poca potencia.
4. Las métricas acumuladas deben compararse al mismo horizonte temporal; ejecuciones incompletas pueden sesgar la comparación.
5. El CSV debe contener una fila por tick para que el análisis temporal represente toda la trayectoria.
6. Las medias temporales globales mezclan todas las condiciones del experimento; para comparar configuraciones se deben consultar las tablas temporales agrupadas por factores.
7. La media temporal global usa todo el horizonte, incluidos horarios cerrados, noches y fines de semana. Si el CSV contiene `horario-abierto?`, el programa calcula además medias, máximos y percentiles solo durante horas abiertas.
8. Los perfiles de trayectoria globales mezclan condiciones experimentales; utiliza los resúmenes temporales por factor para comparar escenarios.
