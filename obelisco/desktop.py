"""Tk desktop laboratory. Analysis only; never dispatches a miner."""
import queue
import threading
from pathlib import Path
from .workbench import TASKS, execute, summary, report_json
from .history import History
from . import __version__

def launch(workspace=".", initial_task="hardware"):
    if initial_task not in TASKS:
        raise ValueError("Módulo inicial inválido.")
    try:
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
    except ImportError as exc:
        raise ValueError("Tkinter no disponible; consulta docs/DESKTOP.md.") from exc
    workspace = Path(workspace).resolve()
    history = History(workspace / "results" / "history.sqlite3")
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        raise ValueError("No existe entorno gráfico disponible.") from exc
    root.title("OBELISCO | Research Workbench " + __version__)
    root.geometry("1100x740")
    root.minsize(780, 500)
    from tkinter import font
    bg, surface, ink, accent, muted = "#0B0D11", "#151A21", "#F1E8DA", "#D5A45E", "#B6B5B2"
    root.configure(background=bg)
    available = set(font.families(root))
    family = "Lato" if "Lato" in available else "TkDefaultFont"
    mono = "DejaVu Sans Mono" if "DejaVu Sans Mono" in available else "TkFixedFont"
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=surface, foreground=ink, font=(family, 10))
    style.configure("TFrame", background=bg)
    style.configure("TLabel", background=bg, foreground=ink)
    style.configure("Title.TLabel", background=bg, foreground=accent, font=(family, 20))
    style.configure("Subtitle.TLabel", background=bg, foreground=muted)
    style.configure("TButton", background=surface, foreground=ink, padding=6)
    style.map("TButton", background=[("active", "#29251F")], foreground=[("disabled", muted)])
    style.configure("Primary.TButton", background=accent, foreground=bg, padding=8)
    style.map("Primary.TButton", background=[("disabled", surface), ("active", "#E9B85E")],
              foreground=[("disabled", muted)])
    style.configure("TEntry", fieldbackground=surface, foreground=ink, insertcolor=ink)
    style.configure("TCombobox", fieldbackground=surface, foreground=ink, arrowcolor=accent)
    style.map("TCombobox", fieldbackground=[("readonly", surface)], foreground=[("readonly", ink)])
    root.option_add("*TCombobox*Listbox.background", surface)
    root.option_add("*TCombobox*Listbox.foreground", ink)
    style.configure("TNotebook", background=bg, borderwidth=0)
    style.configure("TNotebook.Tab", background=surface, foreground=ink, padding=(12, 6))
    style.map("TNotebook.Tab", background=[("selected", "#29251F")], foreground=[("selected", accent)])
    style.configure("Treeview", background=surface, fieldbackground=surface, foreground=ink)
    style.configure("Treeview.Heading", background=bg, foreground=accent)
    style.map("Treeview", background=[("selected", accent)], foreground=[("selected", bg)])
    shell = ttk.Frame(root, padding=16)
    shell.pack(fill="both", expand=True)
    ttk.Label(shell, text="O B E L I S C O   /   CRYPTO MINING", style="Title.TLabel").pack(anchor="w")
    ttk.Label(shell, text="Research Workbench · Laboratorio local · Sin minería activa", style="Subtitle.TLabel").pack(anchor="w", pady=(2,12))
    notebook = ttk.Notebook(shell)
    notebook.pack(fill="both", expand=True)
    lab = ttk.Frame(notebook, padding=12)
    past = ttk.Frame(notebook, padding=12)
    notebook.add(lab, text="Laboratorio")
    notebook.add(past, text="Historial")
    labels = {value[0]: key for key, value in TASKS.items()}
    task = tk.StringVar(value=TASKS[initial_task][0])
    path = tk.StringVar()
    status = tk.StringVar(value="Listo para análisis offline.")
    current = {"report": None, "busy": False}
    events = queue.Queue()
    controls = ttk.Frame(lab)
    controls.pack(fill="x")
    ttk.Label(controls, text="Módulo").grid(row=0,column=0,sticky="w")
    combo = ttk.Combobox(controls, textvariable=task, values=list(labels), state="readonly", width=31)
    combo.grid(row=1,column=0,sticky="ew", padx=(0,8))
    entry = ttk.Entry(controls, textvariable=path)
    entry.grid(row=1,column=1,sticky="ew")
    controls.columnconfigure(1, weight=1)
    ttk.Label(controls,text="Archivo de entrada").grid(row=0,column=1,sticky="w")
    def browse():
        selected = filedialog.askopenfilename(parent=root, filetypes=[("Datos JSON/CSV","*.json *.csv"),("Todos","*")])
        if selected:
            path.set(selected)
    browse_button = ttk.Button(controls,text="Examinar",command=browse)
    browse_button.grid(row=1,column=2,padx=6)
    def example():
        file = TASKS[labels[task.get()]][1]
        path.set(str(workspace / "experiments" / file) if file else "")
    ttk.Button(controls,text="Ejemplo",command=example).grid(row=1,column=3)
    combo.bind("<<ComboboxSelected>>",lambda _: example())
    example()
    frame = ttk.Frame(lab)
    frame.pack(fill="both",expand=True,pady=(12,0))
    output = tk.Text(frame,wrap="none",state="disabled",font=(mono, 10), background=surface, foreground=ink, insertbackground=ink, selectbackground=accent, selectforeground=bg)
    y = ttk.Scrollbar(frame,orient="vertical",command=output.yview)
    x = ttk.Scrollbar(frame,orient="horizontal",command=output.xview)
    output.configure(yscrollcommand=y.set,xscrollcommand=x.set)
    output.grid(row=0,column=0,sticky="nsew")
    y.grid(row=0,column=1,sticky="ns")
    x.grid(row=1,column=0,sticky="ew")
    frame.columnconfigure(0,weight=1)
    frame.rowconfigure(0,weight=1)
    tree = ttk.Treeview(past,columns=("date","task","source"),show="headings",selectmode="browse")
    for col,title,width in [("date","UTC",240),("task","Módulo",200),("source","Origen",180)]:
        tree.heading(col,text=title)
        tree.column(col,width=width)
    tree.pack(fill="both",expand=True)
    def refresh():
        for key in tree.get_children():
            tree.delete(key)
        for row in history.list():
            tree.insert("", "end", iid=row["id"], values=(row["created"],row["task"],row["source"]))
    def display(report):
        current["report"] = report
        output.configure(state="normal")
        output.delete("1.0","end")
        output.insert("end",summary(report)+"\n\n"+report_json(report))
        output.configure(state="disabled")
        export_button.configure(state="normal")
    def open_record():
        if current["busy"]:
            return
        chosen = tree.selection()
        if chosen:
            try:
                display(history.get(chosen[0]))
                notebook.select(lab)
            except Exception as exc:
                messagebox.showerror("Historial",str(exc),parent=root)
    ttk.Button(past,text="Abrir informe",command=open_record).pack(anchor="w",pady=8)
    tree.bind("<Double-1>",lambda _: open_record())
    bar = ttk.Frame(lab)
    bar.pack(fill="x",pady=(10,0))
    def start():
        if current["busy"]:
            return
        selected = labels[task.get()]
        source = path.get().strip() if TASKS[selected][1] else None
        if TASKS[selected][1] and not source:
            messagebox.showwarning("Entrada","Selecciona un archivo.",parent=root)
            return
        current["busy"] = True
        run_button.configure(state="disabled")
        status.set("Analizando en segundo hilo local…")
        def worker():
            try:
                report = execute(selected,source)
                history.add(report)
                events.put(("ok",report))
            except Exception as exc:
                events.put(("error",str(exc)))
        threading.Thread(target=worker,daemon=False).start()
    def export():
        if current["report"] is None:
            return
        target = filedialog.asksaveasfilename(parent=root,defaultextension=".json",filetypes=[("JSON","*.json")])
        if target:
            try:
                Path(target).write_text(report_json(current["report"])+"\n",encoding="utf-8")
                status.set("Informe exportado.")
            except OSError as exc:
                messagebox.showerror("Exportar",str(exc),parent=root)
    run_button = ttk.Button(bar,text="Ejecutar análisis",command=start,style="Primary.TButton")
    run_button.pack(side="left")
    export_button = ttk.Button(bar,text="Exportar JSON",command=export,state="disabled")
    export_button.pack(side="left",padx=8)
    ttk.Label(shell,textvariable=status).pack(anchor="w",pady=(8,0))
    def poll():
        try:
            kind, data = events.get_nowait()
        except queue.Empty:
            pass
        else:
            current["busy"] = False
            run_button.configure(state="normal")
            if kind == "ok":
                try:
                    display(data)
                    refresh()
                    status.set("Informe guardado localmente.")
                except Exception as exc:
                    status.set("Error al mostrar informe.")
                    messagebox.showerror("Informe",str(exc),parent=root)
            else:
                status.set("Análisis rechazado o fallido.")
                messagebox.showerror("Análisis",data,parent=root)
        root.after(100,poll)
    def close():
        if current["busy"]:
            messagebox.showinfo("Análisis activo","Espera a que termine el análisis local.",parent=root)
        else:
            root.destroy()
    root.protocol("WM_DELETE_WINDOW",close)
    refresh()
    root.after(100,poll)
    root.mainloop()
    return 0
