"""Explicit graphical entry to the analysis-only desktop workbench."""
from pathlib import Path
from . import __version__
from .workbench import TASKS
from .preferences import load, save
from .analysis_cli import doctor, initialize
from .readiness import assess

def create_window(workspace):
    try:
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
    except ImportError as exc:
        raise ValueError("Tkinter no disponible. Utiliza el comando start.") from exc
    try:
        root=tk.Tk()
    except tk.TclError as exc:
        raise ValueError("Entorno gráfico no disponible. Utiliza start.") from exc
    root.title("OBELISCO | Centro de inicio "+__version__)
    root.geometry("700x660")
    root.minsize(560,540)
    bg,surface,ink,accent,muted="#0B0D11","#151A21","#F1E8DA","#D5A45E","#B6B5B2"
    root.configure(background=bg)
    style=ttk.Style(root)
    style.theme_use("clam")
    style.configure(".",background=surface,foreground=ink)
    style.configure("TFrame",background=bg)
    style.configure("TLabel",background=bg,foreground=ink)
    style.configure("Brand.TLabel",background=bg,foreground=accent,font=("TkDefaultFont",21))
    style.configure("Hint.TLabel",background=bg,foreground=muted)
    style.configure("TEntry",fieldbackground=surface,foreground=ink,insertcolor=ink)
    style.configure("TCombobox",fieldbackground=surface,foreground=ink,arrowcolor=accent)
    style.map("TCombobox",fieldbackground=[("readonly",surface)],foreground=[("readonly",ink)])
    style.configure("Primary.TButton",background=accent,foreground=bg,padding=10)
    style.map("Primary.TButton",background=[("active","#E9B85E")])
    style.configure("TButton",padding=7)
    panel=ttk.Frame(root,name="panel",padding=22)
    panel.pack(fill="both",expand=True)
    ttk.Label(panel,text="O B E L I S C O",style="Brand.TLabel").pack(anchor="w")
    ttk.Label(panel,text="CRYPTO MINING  /  RESEARCH CONSOLE",style="Hint.TLabel").pack(anchor="w")
    ttk.Label(panel,text="Centro de inicio · Análisis local, sin minería",style="Hint.TLabel").pack(anchor="w",pady=(2,18))
    selected=tk.StringVar(value=str(Path(workspace).expanduser().resolve()))
    labels={value[0]:key for key,value in TASKS.items()}
    reverse={key:label for label,key in labels.items()}
    module=tk.StringVar(value=reverse["hardware"])
    status=tk.StringVar(value="Selecciona el espacio de trabajo.")
    selection={}
    ttk.Label(panel,text="Espacio de trabajo").pack(anchor="w")
    folder=ttk.Frame(panel)
    folder.pack(fill="x",pady=(4,12))
    ttk.Entry(folder,textvariable=selected,state="readonly").pack(side="left",fill="x",expand=True)
    def current():
        return Path(selected.get()).expanduser().resolve()
    def refresh():
        try:
            module.set(reverse[load(current())["initial_module"]])
            status.set("Preferencias locales cargadas.")
        except (OSError,ValueError) as exc:
            module.set(reverse["hardware"])
            status.set("Preferencias no leídas: "+str(exc))
    def browse():
        choice=filedialog.askdirectory(parent=root,mustexist=True)
        if choice:
            selected.set(str(Path(choice).resolve()))
            refresh()
    ttk.Button(folder,text="Cambiar",command=browse).pack(side="left",padx=(8,0))
    ttk.Label(panel,text="Módulo inicial del escritorio").pack(anchor="w")
    ttk.Combobox(panel,name="module",values=list(labels),textvariable=module,state="readonly").pack(fill="x",pady=(4,10))
    def store():
        try:
            save(current(),{"schema":1,"initial_module":labels[module.get()]})
            status.set("Preferencias guardadas.")
        except (OSError,ValueError,KeyError) as exc:
            messagebox.showerror("Preferencias",str(exc),parent=root)
    ttk.Button(panel,name="save",text="Guardar preferencias",command=store).pack(anchor="w")
    result=tk.Text(panel,name="diagnostic",height=6,wrap="word",state="disabled",
                   background=surface,foreground=ink,font=("TkFixedFont",10))
    def diagnose():
        try:
            r=doctor(current())
            h=r["hardware"]
            text=("Sistema: "+str(h.get("os","No disponible"))+
                  "\nCPU: "+str(h.get("cpu","No disponible"))+
                  "\nRAM GiB: "+str(h.get("ram_gib","No disponible"))+
                  "\nRecursos gráficos: "+("Correctos" if r["package"]["static_asset_budget_pass"] else "Revisar")+
                  "\nEjemplos: "+str(sum(c["status"]=="matches_bundled_example" for c in r["examples"]))+
                  " / "+str(len(r["examples"]))+"\nValidación física: pendiente.")
            result.configure(state="normal")
            result.delete("1.0","end")
            result.insert("end",text)
            result.configure(state="disabled")
            status.set("Diagnóstico local completado.")
        except (OSError,ValueError,RuntimeError) as exc:
            messagebox.showerror("Diagnóstico",str(exc),parent=root)
    def manage_workspace():
        from .workspace_center import launch as manage
        try:
            manage(current(),root)
        except (OSError,ValueError,RuntimeError) as exc:
            messagebox.showerror("Espacio de trabajo",str(exc),parent=root)
    ttk.Button(panel,name="workspace",text="Respaldo e historial",command=manage_workspace).pack(anchor="w",pady=(6,0))
    def dashboard():
        from .dashboard import launch as open_dashboard
        try:
            open_dashboard(root)
        except (OSError,ValueError,RuntimeError) as exc:
            messagebox.showerror("Panel de hardware",str(exc),parent=root)
    ttk.Button(panel,name="dashboard",text="Panel de hardware",command=dashboard).pack(anchor="w",pady=(6,0))
    def treasury_dashboard():
        from .treasury_gui import launch as open_treasury
        try:
            open_treasury(root)
        except (OSError,ValueError,RuntimeError) as exc:
            messagebox.showerror("Panel de tesorería",str(exc),parent=root)
    ttk.Button(panel,name="treasury",text="Panel de tesorería",command=treasury_dashboard).pack(anchor="w",pady=(6,0))
    ttk.Button(panel,name="diagnose",text="Diagnóstico del equipo",command=diagnose).pack(anchor="w",pady=(8,4))
    result.pack(fill="both",expand=True)
    def open_desktop():
        try:
            if not assess()["static_asset_budget_pass"]:
                raise ValueError("Recursos de interfaz incompletos.")
            workspace=current()
            chosen=labels[module.get()]
            initialize(workspace)
            selection.update(workspace=workspace,initial_task=chosen)
            root.destroy()
        except (OSError,ValueError,KeyError,RuntimeError) as exc:
            messagebox.showerror("Inicio",str(exc),parent=root)
    ttk.Button(panel,name="open",text="Abrir laboratorio",command=open_desktop,style="Primary.TButton").pack(fill="x",pady=(12,5))
    ttk.Label(panel,textvariable=status,wraplength=510,style="Hint.TLabel").pack(anchor="w")
    refresh()
    return root,selection

def launch(workspace):
    root,selection=create_window(workspace)
    root.mainloop()
    if selection:
        from .desktop import launch as desktop
        return desktop(selection["workspace"],initial_task=selection["initial_task"])
    return 0
