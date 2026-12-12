cd "$(dirname "$0")"
for e in Inf_Base_14dias Inf_Mochilas_14dias Inf_Ruido_Acoplamiento_14dias Inf_Agrupacion_Desvios_14dias Inf_Factorial_14dias; do
  s=$(date +%s); ./run_nl.sh experimentos_informe_behaviorspace.xml $e $e.csv 16 > $e.log 2>&1; echo "$e $(( $(date +%s)-s ))s rows=$(wc -l < $e.csv)" >> tiempos.txt
done
echo DONE >> tiempos.txt
