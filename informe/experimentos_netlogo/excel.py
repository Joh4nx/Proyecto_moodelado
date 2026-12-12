import sys, pandas as pd
from pathlib import Path
from openpyxl import Workbook
from openpyxl.chart import LineChart, BarChart, Reference
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils.dataframe import dataframe_to_rows
D=Path(sys.argv[1]); out=D/"Resultados_simulacion_UCB.xlsx"
wb=Workbook(); hdr=PatternFill("solid",fgColor="2A6F97"); hf=Font(bold=True,color="FFFFFF")
def hoja(nombre,df,titulo):
    ws=wb.create_sheet(nombre); ws["A1"]=titulo; ws["A1"].font=Font(bold=True,size=13)
    for r_i,row in enumerate(dataframe_to_rows(df,index=False,header=True),start=3):
        for c_i,v in enumerate(row,start=1):
            c=ws.cell(row=r_i,column=c_i,value=(round(v,3) if isinstance(v,float) else v))
            if r_i==3: c.fill=hdr; c.font=hf; c.alignment=Alignment(wrap_text=True)
    for col in ws.columns: ws.column_dimensions[col[0].column_letter].width=16
    ws.freeze_panes="A4"; return ws
wb.remove(wb.active)
p=pd.read_csv(D/"perfil_horario_base_lunes_viernes.csv"); p=p[(p.hora>=7)&(p.hora<=22)]
p=p.rename(columns={"pct_p0":"Agora %","pct_p1":"Piso 1 %","pct_p2":"Piso 2 %","pct_p3":"Piso 3 %","pct_p4":"Piso 4 %","pct_p5":"Piso 5 %","n_agentes":"Agentes","puestos-fisicamente-ocupados":"Puestos ocupados","tasa-llegada":"Llegadas/min"})
ws=hoja("Perfil horario base",p,"Perfil horario de ocupación – escenario base NetLogo (lun-vie, media de 5 réplicas)")
ch=LineChart(); ch.title="Ocupación por piso según la hora"; ch.y_axis.title="% de capacidad"; ch.x_axis.title="Hora"
n=len(p); ch.add_data(Reference(ws,min_col=2,max_col=7,min_row=3,max_row=3+n),titles_from_data=True)
ch.set_categories(Reference(ws,min_col=1,min_row=4,max_row=3+n)); ch.width=22; ch.height=11
ch.x_axis.delete=False; ch.y_axis.delete=False; ch.legend.position="b"; ws.add_chart(ch,"L3")
b=pd.read_csv(D/"resumen_por_corrida_Inf_Base_14dias.csv")
hoja("Corridas base",b[["run","total-llegadas","pct_media_total","pct_media_biblio","pct_media_agora","ocup_max_total","mochilas_media","mochilas_max","rechazos-acumulados","flujo-a-agora","flujo-a-biblioteca"]],"Escenario base: 5 réplicas de 14 días")
m=pd.read_csv(D/"escenario_mochilas.csv"); hoja("Esc. mochilas",m,"Sensibilidad al tiempo máximo de mochila (3 réplicas por nivel)")
r=pd.read_csv(D/"escenario_ruido_acoplamiento.csv"); ws=hoja("Esc. ruido",r,"Ruido del Ágora y acoplamiento con la biblioteca (media de 3 réplicas)")
bc=BarChart(); bc.title="Ocupación media biblioteca (%)"; bc.add_data(Reference(ws,min_col=7,min_row=3,max_row=12),titles_from_data=True)
bc.set_categories(Reference(ws,min_col=2,min_row=4,max_row=12)); bc.width=18; bc.height=9; bc.varyColors=False; bc.legend=None; bc.x_axis.delete=False; bc.y_axis.delete=False; bc.x_axis.title="ruido-agora-base (cada grupo: acople 0 / 0.25 / 0.5)"; ws.add_chart(bc,"K3")
a=pd.read_csv(D/"escenario_agrupacion_desvios.csv"); hoja("Esc. grupos-desvio",a,"Agrupación y regla de desvío (media y desviación de 3 réplicas)")
f=pd.read_csv(D/"factorial_efectos_principales.csv"); hoja("Factorial 2^4",f,"Diseño factorial 2^4 – efectos principales (48 corridas)")
# ---- Vensim alineado con NetLogo
from openpyxl.chart import ScatterChart, Series
from openpyxl.formatting.rule import ColorScaleRule
def comp(nombre,fn,titulo):
    d=pd.read_csv(D/fn).drop(columns=["clave"]); d.columns=["Indicador","NetLogo (media 5 réplicas)","NetLogo (desv. est.)","Vensim","Diferencia","Diferencia %"]
    ws=hoja(nombre,d,titulo); ws.column_dimensions["A"].width=36; n=len(d)
    for r in range(4,4+n): # diferencias con formula para que se puedan recalcular
        ws[f"E{r}"]=f"=D{r}-B{r}"; ws[f"F{r}"]=f'=IF(B{r}=0,"",100*E{r}/B{r})'; ws[f"E{r}"].number_format="0.000"; ws[f"F{r}"].number_format="0.00"
    bc=BarChart(); bc.title="Ocupación media (%)"
    for c in (2,4): bc.add_data(Reference(ws,min_col=c,min_row=3,max_row=10),titles_from_data=True)
    bc.set_categories(Reference(ws,min_col=1,min_row=4,max_row=10)); bc.width=20; bc.height=10; bc.x_axis.delete=False; bc.y_axis.delete=False; bc.legend.position="b"; ws.add_chart(bc,"H3"); return ws
comp("Vensim vs NetLogo base","comparacion_base_vensim_netlogo.csv","Escenario base: Vensim alineado frente a NetLogo (14 días, horario abierto)")
comp("Demanda x2","comparacion_demanda_x2_vensim_netlogo.csv","Demanda duplicada: Vensim frente a NetLogo (5 réplicas con llegadas x2)")
c=pd.read_csv(D/"concordancia_resumen.csv").drop(columns=["clave"]); c.columns=["Indicador","r de Pearson","Error absoluto medio","Sesgo (Vensim - NetLogo)","RMSE","Error máximo","Mínimo NetLogo","Máximo NetLogo"]
ws=hoja("Concordancia",c,"Concordancia en las 37 combinaciones de parámetros simuladas en ambos modelos"); ws.column_dimensions["A"].width=36
for row in ws.iter_rows(min_row=4,max_row=3+len(c),min_col=2,max_col=2): row[0].number_format="0.0000"; row[0].value=float(c.iloc[row[0].row-4,1])
e=pd.read_csv(D/"concordancia_37_escenarios.csv"); cols=["tiempo-max-mochila","ruido-agora-base","acople-ruido-agora-biblio","prob-en-grupo","regla-desvio","pct_media_biblio_nl","pct_media_biblio_vs","pct_media_agora_nl","pct_media_agora_vs","mochilas_media_nl","mochilas_media_vs","ruido_p1_nl","ruido_p1_vs","flujo-a-biblioteca_nl","flujo-a-biblioteca_vs"]
e=e[cols]; e.columns=cols[:5]+["Bibl. % NetLogo","Bibl. % Vensim","Ágora % NetLogo","Ágora % Vensim","Mochilas NetLogo","Mochilas Vensim","Ruido P1 NetLogo","Ruido P1 Vensim","Mov. Bibl. NetLogo","Mov. Bibl. Vensim"]
ws=hoja("37 escenarios",e,"Las 37 combinaciones: media de NetLogo y resultado de Vensim"); n=len(e)
ws["Q3"]="r Biblioteca"; ws["R3"]=f"=CORREL(F4:F{3+n},G4:G{3+n})"; ws["Q4"]="r Ágora"; ws["R4"]=f"=CORREL(H4:H{3+n},I4:I{3+n})"; ws["R3"].number_format=ws["R4"].number_format="0.0000"
for x in("Q3","Q4"): ws[x].font=Font(bold=True)
sc=ScatterChart(); sc.title="Ocupación Biblioteca: NetLogo (x) y Vensim (y)"; sc.style=13; s_=Series(Reference(ws,min_col=7,min_row=4,max_row=3+n),Reference(ws,min_col=6,min_row=4,max_row=3+n),title="37 escenarios"); s_.marker.symbol="circle"; s_.marker.size=7; s_.graphicalProperties.line.noFill=True
sc.series.append(s_); sc.x_axis.title="NetLogo (%)"; sc.y_axis.title="Vensim (%)"; sc.x_axis.scaling.min=sc.y_axis.scaling.min=20; sc.x_axis.scaling.max=sc.y_axis.scaling.max=36; sc.x_axis.delete=False; sc.y_axis.delete=False; sc.legend=None; sc.width=16; sc.height=11; ws.add_chart(sc,"Q6")
f=pd.read_csv(D/"efectos_netlogo_vs_vensim.csv"); f.columns=["Hipótesis","Efecto","NetLogo","Vensim"]; ws=hoja("Efectos por hipótesis",f,"Efecto de cada cambio según cada modelo"); ws.column_dimensions["B"].width=52
q=pd.read_csv(D/"perfil_15min_base_netlogo_vs_vensim.csv"); q["min"]=q["min"]/60; q=q.rename(columns={"min":"Hora"}); q=q[["Hora"]+[f"{z} {m}" for z in["Biblioteca","Ágora","Piso 1","Piso 2","Piso 3","Piso 4","Piso 5"] for m in("NetLogo","Vensim")]]
ws=hoja("Perfil NetLogo-Vensim",q,"Ocupación (%) cada 15 min, lunes a viernes, escenario base"); n=len(q); ch=LineChart(); ch.title="Ocupación de la Biblioteca (%)"; ch.add_data(Reference(ws,min_col=2,max_col=3,min_row=3,max_row=3+n),titles_from_data=True); ch.set_categories(Reference(ws,min_col=1,min_row=4,max_row=3+n)); ch.width=22; ch.height=11; ch.x_axis.delete=False; ch.y_axis.delete=False; ch.legend.position="b"; ch.x_axis.tickLblSkip=8; ch.x_axis.number_format="0"; ws.add_chart(ch,"E6")
for c_ in 'AB': wb['Factorial 2^4'].column_dimensions[c_].width=28
for ws in wb:
    for c in ws._charts:
        for o in (c.title, c.legend, c.x_axis.title, c.y_axis.title):
            if o is not None: o.overlay=False
wb.save(out); print('ok')
