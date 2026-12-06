"""Graphical delivery utility for reviewed, extracted analysis-only candidates.

Run from a trusted source checkout with Python/Tk. Never launches a package,
creates a shortcut or service, downloads files, or requests elevation.
"""
from pathlib import Path
from queue import Queue, Empty
from threading import Thread
from obelisco import __version__
from tools import delivery

def perform(action,source,parent,inventory_path,inventory_hash,confirmed=False):
    if action not in ("verify","install","remove"):
        raise ValueError("Acción no permitida.")
    if not inventory_path.strip() or not inventory_hash.strip():
        raise ValueError("Selecciona el inventario y proporciona su SHA-256 confiable.")
    if action in ("verify","install") and not source.strip():
        raise ValueError("Selecciona la carpeta extraída del programa.")
    if action in ("install","remove"):
        if not confirmed:
            raise ValueError("Se requiere confirmación explícita.")
        if not parent.strip():
            raise ValueError("Selecciona una carpeta de programas existente.")
    entries=delivery.read_inventory(Path(inventory_path),inventory_hash.strip())
    if action=="verify":
        actual=delivery.verify(Path(source),entries)
        return "Integridad comprobada: "+str(len(actual))+" archivos/enlaces. Sin autenticación del distribuidor."
    if action=="install":
        result=delivery.install(Path(source),Path(parent),__version__,entries)
        return "Instalación verificada: "+result["installed"]+". Apertura manual del programa."
    result=delivery.remove(Path(parent),__version__,entries)
    return ("Archivos verificados eliminados. " +
            ("Queda la carpeta para revisión manual." if result["directory_remaining"] else "Carpeta del programa eliminada."))

def create_window():
    try:
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
    except ImportError as exc:
        raise ValueError("Tkinter no disponible. Utiliza tools.delivery.") from exc
    try:
        root=tk.Tk()
    except tk.TclError as exc:
        raise ValueError("Entorno gráfico no disponible. Utiliza tools.delivery.") from exc
    root.title("OBELISCO | Entrega "+__version__)
    root.geometry("820x600")
    root.minsize(620,540)
    bg,surface,ink,gold,muted="#0B0D11","#151A21","#F1E8DA","#D5A45E","#B6B5B2"
    root.configure(background=bg)
    style=ttk.Style(root)
    style.theme_use("clam")
    style.configure(".",background=surface,foreground=ink)
    style.configure("TFrame",background=bg)
    style.configure("TLabel",background=bg,foreground=ink)
    style.configure("Brand.TLabel",foreground=gold,font=("TkDefaultFont",22))
    style.configure("Hint.TLabel",foreground=muted)
    style.configure("TEntry",fieldbackground=surface,foreground=ink,insertcolor=ink)
    style.configure("TButton",padding=8)
    style.configure("Primary.TButton",background=gold,foreground=bg,padding=8)
    style.map("Primary.TButton",background=[("active","#E9B85E")])
    panel=ttk.Frame(root,name="panel",padding=22)
    panel.pack(fill="both",expand=True)
    ttk.Label(panel,text="O B E L I S C O",style="Brand.TLabel").pack(anchor="w")
    ttk.Label(panel,text="CRYPTO MINING / PRODUCT DELIVERY",style="Hint.TLabel").pack(anchor="w")
    ttk.Label(panel,text="Candidata analítica interna · Sin firma digital · "+__version__).pack(anchor="w",pady=(4,10))
    ttk.Label(panel,text="Verifica primero el archivo descargado y su procedencia. Extrae el paquete completo antes de usar esta herramienta. Usa una huella de inventario obtenida de una fuente confiable independiente.",
              wraplength=560,style="Hint.TLabel").pack(anchor="w",pady=(0,12))
    values={k:tk.StringVar(value="") for k in ("source","parent","inventory","digest")}
    controls=[]
    for key,label in (("source","Carpeta extraída Obelisco"),("parent","Carpeta de programas existente, separada de tus datos"),
                      ("inventory","Archivo native-inventory.json"),("digest","SHA-256 del inventario, obtenido de fuente confiable")):
        ttk.Label(panel,text=label,wraplength=560).pack(anchor="w")
        row=ttk.Frame(panel)
        row.pack(fill="x",pady=(3,9))
        entry=ttk.Entry(row,textvariable=values[key])
        entry.pack(side="left",fill="x",expand=True)
        controls.append(entry)
        if key!="digest":
            def browse(k=key):
                choice=(filedialog.askopenfilename(parent=root,filetypes=[("JSON","*.json")])
                        if k=="inventory" else filedialog.askdirectory(parent=root,mustexist=True))
                if choice:
                    values[k].set(choice)
            button=ttk.Button(row,text="Elegir",command=browse)
            button.pack(side="left",padx=(8,0))
            controls.append(button)
    status=tk.StringVar(value="Sin operaciones realizadas.")
    buttons=ttk.Frame(panel,name="actions")
    buttons.pack(fill="x",pady=(10,12))
    worker=None
    results=Queue(maxsize=1)
    def close():
        if worker is not None:
            status.set("Operación en curso. Cierra cuando termine.")
            return
        root.destroy()
    root.protocol("WM_DELETE_WINDOW",close)
    def poll():
        nonlocal worker
        try:
            message=results.get_nowait()
        except Empty:
            root.after(40,poll)
            return
        worker.join()
        worker=None
        status.set(message)
        for control in controls:
            control.state(["!disabled"])
    def action(name):
        nonlocal worker
        if worker is not None:
            return
        snapshot={k:v.get() for k,v in values.items()}
        confirmed=False
        if name!="verify":
            try:
                if not snapshot["parent"].strip():
                    raise ValueError("Selecciona una carpeta de programas.")
                target=delivery.destination(Path(snapshot["parent"]),__version__)
            except (OSError,ValueError) as exc:
                status.set("Operación rechazada: "+str(exc))
                return
            prompt=("Instalar en una carpeta nueva:\n" if name=="install" else
                    "Eliminar únicamente archivos verificados de:\n")
            confirmed=messagebox.askyesno("Confirmar operación",prompt+str(target)+
                "\nEl programa debe estar cerrado. No uses una carpeta de datos.",parent=root,default="no")
            if not confirmed:
                status.set("Operación cancelada.")
                return
        for control in controls:
            control.state(["disabled"])
        status.set("Comprobando archivos. No cierres la ventana durante la operación.")
        def work():
            # No Tk access from the worker; immutable local input snapshot.
            try:
                message=perform(name,snapshot["source"],snapshot["parent"],snapshot["inventory"],snapshot["digest"],confirmed)
            except Exception as exc:
                message="Operación no completada: "+str(exc)+". Revisa cualquier carpeta parcial antes de repetir."
            results.put(message)
        worker=Thread(target=work,daemon=False,name="obelisco-explicit-delivery")
        try:
            worker.start()
        except RuntimeError as exc:
            worker=None
            status.set("No se pudo iniciar la operación: "+str(exc))
            for control in controls:
                control.state(["!disabled"])
            return
        root.after(40,poll)
    for name,label in (("verify","Verificar"),("install","Instalar"),("remove","Eliminar")):
        button=ttk.Button(buttons,name=name,text=label,command=lambda n=name:action(n),
                          style="Primary.TButton" if name=="install" else "TButton")
        button.pack(side="left",padx=(0,8))
        controls.append(button)
    ttk.Label(panel,textvariable=status,wraplength=560,style="Hint.TLabel").pack(anchor="w",fill="x")
    return root,values,status

def main():
    try:
        root,_,_=create_window()
    except (ValueError,RuntimeError) as exc:
        print("No se pudo abrir el asistente: "+str(exc))
        return 2
    root.mainloop()
    return 0

if __name__=="__main__":
    raise SystemExit(main())
