# Informe de análisis: prueba_1dia

- Filas válidas en el CSV: **1,441**
- Ejecuciones identificadas: **1**
- Pasos registrados por ejecución: **mínimo 1441, mediana 1441, máximo 1441**
- Ejecuciones que alcanzan el horizonte configurado: **1/1**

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

- Indicadores previstos presentes: **5**
- Indicadores previstos ausentes: **1**
- Ausentes: `ticks`

## Verificación de duración

- Proporción que alcanza 1440 ticks (o el horizonte informado): **100.0%**

## Advertencias para la interpretación

1. Una media alta no es automáticamente mejor: debe interpretarse según el indicador. Por ejemplo, más ocupación puede significar uso eficiente, pero también saturación.
2. Una correlación no demuestra causalidad. La lectura causal debe apoyarse en el diseño experimental y en controles adecuados.
3. Si hay pocas repeticiones por combinación, los intervalos serán amplios y las pruebas tendrán poca potencia.
4. Las métricas acumuladas deben compararse al mismo horizonte temporal; ejecuciones incompletas pueden sesgar la comparación.
5. El CSV debe contener una fila por tick para que el análisis temporal represente toda la trayectoria.
6. Las medias temporales globales mezclan todas las condiciones del experimento; para comparar configuraciones se deben consultar las tablas temporales agrupadas por factores.
7. La media temporal global usa todo el horizonte, incluidos horarios cerrados, noches y fines de semana. Si el CSV contiene `horario-abierto?`, el programa calcula además medias, máximos y percentiles solo durante horas abiertas.
8. Los perfiles de trayectoria globales mezclan condiciones experimentales; utiliza los resúmenes temporales por factor para comparar escenarios.
