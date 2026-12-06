"""Local graphical backup, recovery and historical report export."""
import json
from pathlib import Path
from queue import Queue, Empty
from threading import Thread
from . import __version__
from . import workspace_backup as backup

def reports(workspace):
    rows=backup.read_history(backup.root_for(workspace))
    return [{"id":r["id"],"created":r["created"],"task":r["task"],"source":r["source"]}
            for r in (rows or [])]

def perform(action,workspace,source="",target="",key="",confirmed=False):
    if action=="history":
        return {"reports":reports(workspace),"operational_authorization":False}
    if action not in ("backup","inspect","restore","export"):
        raise ValueError("Acción no permitida.")
    if action in ("backup","restore","export") and confirmed is not True:
        raise ValueError("Se requiere confirmación explícita.")
    if action in ("inspect","restore") and not source.strip():
        raise ValueError("Selecciona el archivo de copia.")
    if action!="inspect" and not target.strip():
        raise ValueError("Selecciona un destino nuevo.")
    if action=="backup":
        return backup.export(workspace,target)
    if action=="inspect":
        return backup.inspect(source)
    if action=="restore":
        return backup.restore(source,target)
    root=backup.root_for(workspace)
    output=Path(target).expanduser()
    if backup.link(output) or output.resolve().is_relative_to(root):
        raise ValueError("Exporta fuera del espacio original.")
    if not isinstance(key,str) or not backup.ID.fullmatch(key):
        raise ValueError("Selecciona un informe válido.")
    rows=backup.read_history(root) or []
    row=next((r for r in rows if r["id"]==key),None)
    if row is None:
        raise ValueError("Informe no encontrado.")
    raw=row["payload"].encode("utf-8")
    with output.open("xb") as stream:
        stream.write(raw)
    return {"file":str(output),"report_id":key,"sha256":backup.digest(raw),
            "operational_authorization":False}

def create_window(workspace,parent=None):
    try:
        import tkinter as tk
        from tkinter import ttk,filedialog,messagebox
    except ImportError as exc:
        raise ValueError("Tk no disponible; usa los comandos de respaldo.") from exc
    try:
        root=tk.Toplevel(parent) if parent is not None else tk.Tk()
    except tk.TclError as exc:
        raise ValueError("Entorno gráfico no disponible.") from exc
    workspace=Path(workspace).expanduser().resolve()
    root.title("OBELISCO | Respaldo e historial "+__version__)
    root.geometry("800x620")
    root.minsize(620,540)
    bg,surface,ink,gold="#0B0D11","#151A21","#F1E8DA","#D5A45E"
    root.configure(background=bg)
    style=ttk.Style(root)
    style.theme_use("clam")
    style.configure("Workspace.TFrame",background=bg)
    style.configure("Workspace.TLabel",background=bg,foreground=ink)
    style.configure("WorkspaceBrand.TLabel",background=bg,foreground=gold,font=("TkDefaultFont",20))
    style.configure("Workspace.TButton",background=surface,foreground=ink,padding=8)
    style.configure("Workspace.TEntry",fieldbackground=surface,foreground=ink,insertcolor=ink)
    panel=ttk.Frame(root,name="panel",padding=18,style="Workspace.TFrame")
    panel.pack(fill="both",expand=True)
    ttk.Label(panel,text="O B E L I S C O",style="WorkspaceBrand.TLabel").pack(anchor="w")
    ttk.Label(panel,text="CENTRO DE RESPALDO E HISTORIAL",style="Workspace.TLabel").pack(anchor="w")
    ttk.Label(panel,text=str(workspace),wraplength=550,style="Workspace.TLabel").pack(anchor="w",pady=5)
    ttk.Label(panel,text="Cierra otros laboratorios antes de copiar. Las copias no están cifradas; no incluyen todos los archivos.",wraplength=550,style="Workspace.TLabel").pack(anchor="w")
    fields={k:tk.StringVar(value="") for k in ("source","target","key")}
    controls=[]
    for key,label in (("source","Copia existente (para verificar/restaurar)"),
                      ("target","Destino nuevo (archivo JSON o carpeta de restauración)")):
        ttk.Label(panel,text=label,style="Workspace.TLabel",wraplength=550).pack(anchor="w",pady=(8,2))
        row=ttk.Frame(panel,style="Workspace.TFrame")
        row.pack(fill="x")
        entry=ttk.Entry(row,textvariable=fields[key],style="Workspace.TEntry")
        entry.pack(side="left",fill="x",expand=True)
        controls.append(entry)
        if key=="source":
            def choose():
                path=filedialog.askopenfilename(parent=root,filetypes=[("JSON","*.json")])
                if path:
                    fields["source"].set(path)
            button=ttk.Button(row,text="Elegir",command=choose,style="Workspace.TButton")
            button.pack(side="left",padx=4)
            controls.append(button)
    ttk.Label(panel,text="Informe histórico (actualiza historial para seleccionar)",style="Workspace.TLabel").pack(anchor="w",pady=(8,2))
    selector=ttk.Combobox(panel,name="reports",textvariable=fields["key"],state="readonly",values=())
    selector.pack(fill="x")
    controls.append(selector)
    status=tk.StringVar(value="Sin operaciones realizadas.")
    output=tk.Text(panel,name="result",height=8,wrap="word",state="disabled",background=surface,foreground=ink)
    worker=None
    results=Queue(maxsize=1)
    def close():
        if worker is not None:
            status.set("Operación activa; cierra cuando termine.")
            return
        root.destroy()
    root.protocol("WM_DELETE_WINDOW",close)
    def poll():
        nonlocal worker
        try:
            ok,result=results.get_nowait()
        except Empty:
            root.after(40,poll)
            return
        worker.join()
        worker=None
        for control in controls:
            control.state(["!disabled"])
        if ok and "reports" in result and isinstance(result["reports"],list):
            selector.configure(values=[r["id"] for r in result["reports"]])
            fields["key"].set("")
        output.configure(state="normal")
        output.delete("1.0","end")
        output.insert("end",json.dumps(result,ensure_ascii=False,indent=2) if ok else result)
        output.configure(state="disabled")
        status.set("Operación completada." if ok else "Operación no completada. Revisa archivos parciales.")
    def action(name):
        nonlocal worker
        if worker is not None:
            return
        values={k:v.get() for k,v in fields.items()}
        confirmed=False
        if name in ("backup","restore","export"):
            if not values["target"].strip():
                status.set("Selecciona un destino nuevo.")
                return
            confirmed=messagebox.askyesno("Confirmar escritura","Crear un destino nuevo sin sobrescribir:\n"+
                str(Path(values["target"]).expanduser().resolve())+
                "\n¿Confirmas que las otras instancias están cerradas?",parent=root,default="no")
            if not confirmed:
                status.set("Operación cancelada.")
                return
        for control in controls:
            control.state(["disabled"])
        status.set("Comprobando datos locales...")
        def work():
            try:
                results.put((True,perform(name,workspace,**values,confirmed=confirmed)))
            except Exception as exc:
                results.put((False,str(exc)))
        worker=Thread(target=work,daemon=False,name="obelisco-workspace-operation")
        try:
            worker.start()
        except RuntimeError as exc:
            worker=None
            for control in controls:
                control.state(["!disabled"])
            status.set("No se pudo iniciar: "+str(exc))
            return
        root.after(40,poll)
    actions=ttk.Frame(panel,name="actions",style="Workspace.TFrame")
    actions.pack(fill="x",pady=8)
    for i,(name,label) in enumerate((("history","Historial"),("backup","Crear copia"),("inspect","Verificar copia"),
                                     ("restore","Restaurar"),("export","Exportar informe"))):
        button=ttk.Button(actions,name=name,text=label,command=lambda n=name:action(n),style="Workspace.TButton")
        button.grid(row=i//3,column=i%3,sticky="ew",padx=2,pady=2)
        actions.columnconfigure(i%3,weight=1)
        controls.append(button)
    output.pack(fill="both",expand=True)
    ttk.Label(panel,textvariable=status,style="Workspace.TLabel",wraplength=550).pack(anchor="w")
    return root,fields,status

def launch(workspace,parent=None):
    root,_,_=create_window(workspace,parent)
    if parent is None:
        root.mainloop()
    else:
        root.transient(parent)
        root.grab_set()
        parent.wait_window(root)
    return 0
