#!/bin/bash
# uso: run_nl.sh setup.xml experimento salida.csv threads
NL="C:/Program Files/NetLogo 7.0.4"
"$NL/runtime/bin/java.exe" -XX:MaxRAMPercentage=50 -Dfile.encoding=UTF-8 "-Dnetlogo.extensions.dir=$NL/extensions" "-Dnetlogo.models.dir=$NL/models" --add-exports=java.base/java.lang=ALL-UNNAMED --add-exports=java.desktop/sun.awt=ALL-UNNAMED --add-exports=java.desktop/sun.java2d=ALL-UNNAMED -classpath "$NL/app/netlogo-7.0.4.jar" org.nlogo.headless.Main --model "$(dirname "$0")/../../UCB_ABM_Ocupacion_Espacios.nlogo.nlogox" --setup-file "$1" --experiment "$2" --table "$3" --threads "${4:-1}"
