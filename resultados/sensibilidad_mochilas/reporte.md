# Informe de análisis: sensibilidad_mochilas

- Filas válidas en el CSV: **12,105**
- Ejecuciones identificadas: **9**
- Pasos registrados por ejecución: **mínimo 1345, mediana 1345, máximo 1345**
- Ejecuciones que alcanzan el horizonte configurado: **9/9**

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

- Indicadores previstos presentes: **11**
- Indicadores previstos ausentes: **1**
- Ausentes: `puestos-usados-total`

## Tendencias del tiempo máximo de mochila

                                                           metrica  spearman_rho  p_spearman  pendiente_lineal  r_lineal  p_lineal  error_pendiente  n  p_spearman_holm
                                    ocupacion-piso-5__media_tiempo     -0.843274    0.004290         -0.010359 -0.754861  0.018714         0.003402  9         0.210198
                           ocupacion-piso-5__media_horario_abierto     -0.843274    0.004290         -0.018856 -0.757704  0.018020         0.006138  9         0.210198
         count turtles with [estado = "descansando"]__media_tiempo     -0.843274    0.004290         -0.011567 -0.775980  0.013962         0.003554  9         0.210198
count turtles with [estado = "descansando"]__media_horario_abierto     -0.843274    0.004290         -0.021036 -0.776144  0.013929         0.006459  9         0.210198
               puestos-fisicamente-ocupados__media_horario_abierto     -0.790569    0.011201         -0.115983 -0.722019  0.028054         0.042007  9         0.504064
                      ruido-promedio-piso-5__media_horario_abierto     -0.790569    0.011201         -0.015985 -0.670139  0.048257         0.006692  9         0.504064
                                    ocupacion-piso-2__media_tiempo     -0.790569    0.011201         -0.036385 -0.750907  0.019709         0.012095  9         0.504064
                           ocupacion-piso-2__media_horario_abierto     -0.790569    0.011201         -0.066594 -0.752623  0.019273         0.022021  9         0.504064
                     flujo-a-biblioteca__media_incremento_por_tick      0.790569    0.011201          0.350413  0.810005  0.008130         0.095886  9         0.504064
    count turtles with [estado = "ocupado"]__media_horario_abierto     -0.790569    0.011201         -0.097127 -0.691262  0.039176         0.038375  9         0.504064
                               ruido-promedio-piso-5__media_tiempo     -0.790569    0.011201         -0.008810 -0.672927  0.046988         0.003660  9         0.504064
             count turtles with [estado = "ocupado"]__media_tiempo     -0.737865    0.023237         -0.051567 -0.679351  0.044147         0.021053  9         0.883015
                        puestos-fisicamente-ocupados__media_tiempo     -0.737865    0.023237         -0.061926 -0.712142  0.031364         0.023074  9         0.883015
                                    ocupacion-piso-1__media_tiempo     -0.052705    0.892879         -0.005881 -0.216751  0.575363         0.010011  9         1.000000
                                    ocupacion-piso-0__media_tiempo      0.316228    0.407084          0.008508  0.455663  0.217716         0.006282  9         1.000000

## Advertencias para la interpretación

1. Una media alta no es automáticamente mejor: debe interpretarse según el indicador. Por ejemplo, más ocupación puede significar uso eficiente, pero también saturación.
2. Una correlación no demuestra causalidad. La lectura causal debe apoyarse en el diseño experimental y en controles adecuados.
3. Si hay pocas repeticiones por combinación, los intervalos serán amplios y las pruebas tendrán poca potencia.
4. Las métricas acumuladas deben compararse al mismo horizonte temporal; ejecuciones incompletas pueden sesgar la comparación.
5. El CSV debe contener una fila por tick para que el análisis temporal represente toda la trayectoria.
6. Las medias temporales globales mezclan todas las condiciones del experimento; para comparar configuraciones se deben consultar las tablas temporales agrupadas por factores.
7. La media temporal global usa todo el horizonte, incluidos horarios cerrados, noches y fines de semana. Si el CSV contiene `horario-abierto?`, el programa calcula además medias, máximos y percentiles solo durante horas abiertas.
8. Los perfiles de trayectoria globales mezclan condiciones experimentales; utiliza los resúmenes temporales por factor para comparar escenarios.
