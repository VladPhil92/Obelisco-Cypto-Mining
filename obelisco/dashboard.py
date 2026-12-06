"""Explicit, read-only hardware dashboard. No automatic sampling or control."""
import math
import time
from queue import Queue, Empty
from threading import Thread
from . import __version__
from .instrumentation import report

UNKNOWN="No disponible"

def numeric(value,unit):
    if type(value) not in (int,float) or not math.isfinite(value):
        return UNKNOWN
    return f"{value:.2f} {unit}".strip()

def view(data):
    h=data["hardware"]
    s=data["instrumentation"]
    e=data["external_meter"]
    cards={
        "cpu":h.get("cpu") or UNKNOWN,
        "logical":numeric(h.get("logical_cpus"),""),
        "memory":numeric(h.get("ram_gib"),"GiB"),
        "platform":str(h.get("os") or UNKNOWN)+" / "+str(h.get("architecture") or UNKNOWN),
        "temperature":"Canales del SO" if s["cpu_temperature_channels"] else UNKNOWN,
        "power":UNKNOWN,
        "hashrate":"Sin medición",
        "income":"Sin medición",
    }
    lines=[]
    for adapter in s["display_adapters"]:
        lines.append(("Adaptador",adapter["label"],adapter["source"],adapter["scope"]))
    for sensor in s["cpu_temperature_channels"]:
        lines.append(("Temperatura CPU",numeric(sensor["value_c"],"°C"),
                      sensor["source"],sensor["driver"]+" / "+(sensor["label"] or sensor["channel"])))
    if not lines:
        lines.append(("Sensores/adaptadores",UNKNOWN,"Sin lectura","No equivale a cero"))
    external="Sin registro externo importado."
    if e is not None:
        external=("Intervalo declarado: "+e["started_at_utc"]+" — "+e["ended_at_utc"]+
                  "\nEnergía: "+numeric(e["declared_energy_wh"],"Wh")+
                  " | Potencia media calculada: "+numeric(e["calculated_mean_wall_watts"],"W")+
                  "\nTemperatura externa: "+numeric(e["declared_temperature_c"],"°C")+
                  " | Ubicación: "+str(e["temperature_location"] or UNKNOWN)+
                  "\nRegistro histórico declarado; sin calibración ni verificación independiente.")
    return {"cards":cards,"rows":lines,"observed_at":s["observed_at_utc"],"external":external}

def create_window(parent=None):
    try:
        import tkinter as tk
        from tkinter import ttk,filedialog
    except ImportError as exc:
        raise ValueError("Tkinter no disponible.") from exc
    try:
        root=tk.Toplevel(parent) if parent is not None else tk.Tk()
    except tk.TclError as exc:
        raise ValueError("Entorno gráfico no disponible.") from exc
    bg,surface,ink,gold,muted="#0B0D11","#151A21","#F1E8DA","#D5A45E","#B6B5B2"
    root.title("OBELISCO | Hardware Intelligence "+__version__)
    root.geometry("960x690")
    root.minsize(640,560)
    root.configure(background=bg)
    style=ttk.Style(root)
    style.theme_use("clam")
    style.configure("HW.TFrame",background=bg)
    style.configure("HWCard.TFrame",background=surface)
    style.configure("HW.TLabel",background=bg,foreground=ink)
    style.configure("HWTitle.TLabel",background=bg,foreground=gold,font=("TkDefaultFont",20))
    style.configure("HWKey.TLabel",background=surface,foreground=muted)
    style.configure("HWValue.TLabel",background=surface,foreground=gold,font=("TkDefaultFont",11,"bold"))
    style.configure("HW.TButton",background=surface,foreground=ink,padding=6)
    style.configure("HW.Treeview",background=surface,fieldbackground=surface,foreground=ink)
    style.configure("HW.Treeview.Heading",background=bg,foreground=gold)
    panel=ttk.Frame(root,name="panel",style="HW.TFrame",padding=14)
    panel.pack(fill="both",expand=True)
    ttk.Label(panel,text="O B E L I S C O  /  HARDWARE INTELLIGENCE",style="HWTitle.TLabel").pack(anchor="w")
    ttk.Label(panel,text="Solo lectura · Sin minería · Actualización manual",style="HW.TLabel").pack(anchor="w")
    cardbox=ttk.Frame(panel,style="HW.TFrame")
    cardbox.pack(fill="x",pady=8)
    values={}
    for i,(key,label) in enumerate((
        ("cpu","Procesador"),("logical","Procesadores lógicos"),("memory","Memoria RAM"),
        ("platform","Sistema / arquitectura"),("temperature","Temperatura CPU"),("power","Potencia actual de pared"),
        ("hashrate","Hashrate físico"),("income","Ingresos reales"))):
        card=ttk.Frame(cardbox,style="HWCard.TFrame",padding=7)
        card.grid(row=i//2,column=i%2,sticky="nsew",padx=3,pady=3)
        cardbox.columnconfigure(i%2,weight=1,uniform="hw")
        ttk.Label(card,text=label,style="HWKey.TLabel").pack(anchor="w")
        values[key]=tk.StringVar(value=UNKNOWN)
        ttk.Label(card,textvariable=values[key],style="HWValue.TLabel",wraplength=280).pack(anchor="w")
    observed=tk.StringVar(value="Sin observación.")
    ttk.Label(panel,textvariable=observed,style="HW.TLabel",wraplength=600).pack(anchor="w")
    table=ttk.Frame(panel,style="HW.TFrame")
    table.pack(fill="both",expand=True,pady=4)
    tree=ttk.Treeview(table,name="channels",columns=("kind","value","source","scope"),
                      show="headings",style="HW.Treeview",height=4)
    for k,label,width in (("kind","Indicador",135),("value","Lectura",180),("source","Origen",145),("scope","Alcance / canal",180)):
        tree.heading(k,text=label)
        tree.column(k,width=width,minwidth=100)
    tree.grid(row=0,column=0,sticky="nsew")
    y=ttk.Scrollbar(table,orient="vertical",command=tree.yview)
    y.grid(row=0,column=1,sticky="ns")
    x=ttk.Scrollbar(table,orient="horizontal",command=tree.xview)
    x.grid(row=1,column=0,sticky="ew")
    tree.configure(yscrollcommand=y.set,xscrollcommand=x.set)
    table.columnconfigure(0,weight=1)
    table.rowconfigure(0,weight=1)
    external=tk.StringVar(value="Sin registro externo importado.")
    ttk.Label(panel,text="MEDICIÓN EXTERNA DECLARADA",style="HW.TLabel").pack(anchor="w")
    ttk.Label(panel,textvariable=external,wraplength=610,style="HW.TLabel").pack(anchor="w",pady=4)
    bar=ttk.Frame(panel,name="actions",style="HW.TFrame")
    bar.pack(fill="x")
    status=tk.StringVar(value="Pulsa Actualizar diagnóstico.")
    buttons=[]
    worker=None
    results=Queue(maxsize=1)
    def poll():
        nonlocal worker
        try:
            ok,data=results.get_nowait()
        except Empty:
            root.after(40,poll)
            return
        worker.join()
        worker=None
        for button in buttons:
            button.state(["!disabled"])
        if not ok:
            status.set("No se pudo actualizar: "+data+". Se conservan las lecturas anteriores.")
            return
        model=view(data)
        for key,value in model["cards"].items():
            values[key].set(value)
        tree.delete(*tree.get_children())
        for row in model["rows"]:
            tree.insert("","end",values=row)
        observed.set("Observado (UTC): "+model["observed_at"]+" · SO, sin calibración independiente.")
        external.set(model["external"])
        status.set("Diagnóstico actualizado.")
    def refresh(path=None):
        nonlocal worker
        if worker is not None:
            return
        for button in buttons:
            button.state(["disabled"])
        status.set("Consultando recursos locales...")
        def work():
            try:
                results.put((True,report(path)))
            except Exception as exc:
                results.put((False,str(exc)[:250]))
        worker=Thread(target=work,daemon=False,name="obelisco-dashboard-read")
        try:
            worker.start()
        except RuntimeError as exc:
            worker=None
            for button in buttons:
                button.state(["!disabled"])
            status.set("No se pudo iniciar: "+str(exc))
            return
        root.after(40,poll)
    def choose():
        path=filedialog.askopenfilename(parent=root,filetypes=[("Registro JSON","*.json")])
        if path:
            refresh(path)
    def close():
        if worker is not None:
            status.set("Consulta activa; cierra al finalizar.")
        else:
            root.destroy()
    root.protocol("WM_DELETE_WINDOW",close)
    for name,label,action in (("refresh","Actualizar diagnóstico",refresh),("import","Importar medición JSON",choose)):
        button=ttk.Button(bar,name=name,text=label,command=action,style="HW.TButton")
        button.pack(side="left",padx=3)
        buttons.append(button)
    ttk.Label(panel,textvariable=status,wraplength=600,style="HW.TLabel").pack(anchor="w",pady=(5,0))
    return root,values,status,external

def launch(parent=None):
    root,_,_,_=create_window(parent)
    if parent is None:
        root.mainloop()
    else:
        root.transient(parent)
        root.grab_set()
        parent.wait_window(root)
    return 0

def gui_check():
    """Exercise the actual Tk refresh action without creating a workspace."""
    root,values,status,external=create_window()
    try:
        button=root.nametowidget("panel.actions.refresh")
        root.update_idletasks()
        button.invoke()
        end=time.monotonic()+20
        while button.instate(["disabled"]):
            if time.monotonic()>end:
                raise ValueError("Tiempo de diagnóstico gráfico excedido.")
            root.update()
            time.sleep(.02)
        if status.get()!="Diagnóstico actualizado." or values["power"].get()!=UNKNOWN:
            raise ValueError("Resultado de diagnóstico gráfico inesperado.")
        if external.get()!="Sin registro externo importado.":
            raise ValueError("Registro externo no solicitado.")
        return {"dashboard_gui_available":True,"refresh_passed":True,"operational_authorization":False}
    finally:
        root.destroy()
