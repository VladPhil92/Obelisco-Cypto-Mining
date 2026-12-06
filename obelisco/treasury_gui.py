"""Manual, local-only treasury window with clearly separated evidence scopes."""
from . import __version__
from .treasury_dashboard import load

UNKNOWN = "No disponible"
SECTIONS = ("Resumen", "Pool", "Pagos", "Economía", "Conversión")
STATUS_LABELS = {"wallet_observed_eligible":"Coincidencias elegibles",
                 "wallet_not_observed":"No observadas en billetera", "amount_conflict":"Importe discrepante",
                 "double_spend_reported":"Doble gasto reportado", "insufficient_confirmations":"Confirmaciones insuficientes",
                 "locked_reported":"Bloqueo reportado"}


def fmt(value, unit=""):
    if value is None:
        return UNKNOWN
    if type(value) is bool:
        return "Sí" if value else "No"
    if isinstance(value, dict):
        return f'{value["nominal"]} {unit} [{value["low"]} — {value["high"]}]'.strip()
    return f"{value} {unit}".strip()


def view(report=None):
    sections = {s:[] for s in SECTIONS}
    if report is None:
        for s in SECTIONS:
            sections[s].append(("Estado", UNKNOWN, "Sin expediente cargado"))
        return sections

    def add(section, label, value, context, unit=""):
        sections[section].append((label, fmt(value, unit), context))

    intent = report["destination_intent"]
    add("Resumen", "Dirección XMR: checksum", report["payout_address_checksum_valid"], "No prueba propiedad")
    add("Resumen", "Destino previsto", intent["provider"]+" / "+intent["asset"], "Intención, no cuenta verificada")
    add("Resumen", "Saldo real XMR", None, "No consultado")
    add("Resumen", "Beneficio verificado", None, "Sin evidencia independiente")
    add("Resumen", "Autorización operativa", False, "Análisis de solo lectura")
    add("Resumen", "Huella del expediente", report.get("input_sha256"), "SHA-256 de archivo local, no autenticidad")
    po, pa, pr, ex = (report[k] for k in ("pool", "payments", "profitability", "exchange"))
    if po is not None:
        s = "Pool"
        add(s, "Captura UTC", po["observed_utc"], "Histórica, no en vivo")
        for label,key,unit,context in (
            ("Pendiente", "pool_pending_xmr", "XMR", "No recibido"),
            ("Pagado acumulado reportado", "pool_cumulative_paid_reported_xmr", "XMR", "No saldo de billetera"),
            ("Pagos primera página", "first_page_paid_xmr", "XMR", "Subconjunto, no sumar al acumulado"),
            ("Cantidad de registros de página", "first_page_count", "", "Primera página únicamente"),
            ("Cantidad acumulada reportada", "reported_payment_count", "", "No historia completa verificada"),
            ("Hashrate reportado", "hashrate_reported_hs", "H/s", "No medición física local"),
            ("Shares válidas", "valid_shares_reported", "", "Reportadas por pool"),
            ("Shares inválidas", "invalid_shares_reported", "", "Reportadas por pool"),
            ("Coherencia de captura", "snapshot_consistency_check", "", "Control aritmético")):
            add(s,label,po[key],context,unit)
        if po["policy_report"] is not None:
            policy=po["policy_report"]
            add(s,"Mínimo general",policy["pool_minimum_wallet_payout_xmr"],"No umbral individual","XMR")
            add(s,"Comisión PPLNS",policy["pplns_fee_percent_reported"],"Política reportada","%")
    if pa is not None:
        s = "Pagos"
        add(s,"Observación de billetera UTC",pa["wallet_observed_utc"],"Declarada, no RPC")
        add(s,"Confirmaciones mínimas",pa["minimum_confirmations_declared"],"Criterio declarado")
        add(s,"Coincidencias elegibles",pa["eligible_observed_xmr"],"No verificación blockchain","XMR")
        for key,label in STATUS_LABELS.items():
            add(s,label,pa["counts_by_status"][key],"Registros en primera página")
    if pr is not None:
        s = "Economía"
        add(s,"Inicio UTC",pr["period"]["started_at_utc"],"Cohorte por fecha de pago")
        add(s,"Cierre UTC",pr["period"]["ended_at_utc"],"No fecha de producción")
        add(s,"Energía declarada",pr["energy_wh"],"Intervalos declarados","Wh")
        add(s,"XMR elegible del período",pr["eligible_cohort_xmr"],"No sumar al acumulado","XMR")
        for label,key in (
            ("Costo eléctrico","electricity_cost_cop"),("Otros costos","other_operating_cop"),
            ("Depreciación","depreciation_cop"),("Impuestos","taxes_cop"),("Costo total","declared_total_cost_cop"),
            ("Valoración de recompensas","eligible_cohort_marked_value_cop"),
            ("Excedente valorado","declared_marked_cohort_surplus_cop"),
            ("Conversión neta declarada","declared_complete_eligible_conversion_proceeds_cop"),
            ("Excedente monetario declarado","declared_conversion_cash_surplus_cop"),
            ("Excedente contable declarado","declared_conversion_accounting_surplus_cop")):
            add(s,label,pr[key],"Nominal [bajo — alto]; no beneficio verificado","COP")
        add(s,"Retorno contable del período",pr["declared_period_return_on_capital_pct"],"No anualizado ni verificado","%")
        if pr["comparison_blockers"]:
            for reason in pr["comparison_blockers"]:
                add(s,"Comparación bloqueada",reason,"Revise expediente")
    if ex is not None:
        s = "Conversión"
        add(s,"Revisión UTC",ex["reviewed_at_utc"],"Fecha declarada, no vigencia actual")
        add(s,"Vencimiento cotización UTC",ex["quote_expires_at_utc"],"Sin cotización en vivo")
        add(s,"Destino",ex["destination_provider"]+" / "+ex["destination_asset"],"No cuenta conectada")
        add(s,"Red de retiro / depósito",ex["withdrawal_network"]+" / "+ex["deposit_network"],"Etiquetas declaradas")
        add(s,"Presupuesto XMR",ex["source_budget_xmr"],"Escenario, no saldo disponible","XMR")
        add(s,"Crédito condicional",ex["conditional_destination_credit"],"No transferencia ni depósito",ex["destination_asset"])
        add(s,"Estado de revisión",ex["review_status"],"No autorización de operación")
        for reason in ex["blockers"]:
            add(s,"Ruta bloqueada",reason,"Revise expediente")
    for section in SECTIONS:
        if not sections[section]:
            sections[section].append(("Estado",UNKNOWN,"Sección no aportada; no equivale a cero"))
    return sections


def create_window(parent=None):
    try:
        import tkinter as tk
        from tkinter import ttk, filedialog
    except ImportError as exc:
        raise ValueError("Tkinter no disponible.") from exc
    try:
        root = tk.Toplevel(parent) if parent is not None else tk.Tk()
    except tk.TclError as exc:
        raise ValueError("Entorno gráfico no disponible.") from exc
    bg,surface,ink,gold = "#0B0D11","#151A21","#F1E8DA","#D5A45E"
    root.title("OBELISCO | Tesorería "+__version__)
    root.geometry("1060x680")
    root.minsize(680,440)
    root.configure(background=bg)
    style=ttk.Style(root)
    style.theme_use("clam")
    style.configure("TR.TFrame",background=bg)
    style.configure("TR.TLabel",background=bg,foreground=ink)
    style.configure("TRTitle.TLabel",background=bg,foreground=gold,font=("TkDefaultFont",20))
    style.configure("TR.TButton",background=surface,foreground=ink,padding=7)
    style.configure("TR.TNotebook",background=bg)
    style.configure("TR.TNotebook.Tab",background=surface,foreground=ink,padding=(10,6))
    style.map("TR.TNotebook.Tab",background=[("selected",gold)],foreground=[("selected",bg)])
    style.configure("TR.Treeview",background=surface,fieldbackground=surface,foreground=ink,rowheight=26)
    style.configure("TR.Treeview.Heading",background=bg,foreground=gold)
    panel=ttk.Frame(root,name="panel",style="TR.TFrame",padding=14)
    panel.pack(fill="both",expand=True)
    ttk.Label(panel,text="O B E L I S C O  /  TESORERÍA",style="TRTitle.TLabel").pack(anchor="w")
    ttk.Label(panel,text="Análisis local • Sin minería, custodia ni transferencias",style="TR.TLabel").pack(anchor="w")
    status=tk.StringVar(master=root,value="SIN DATOS · Importe un expediente o abra la demostración.")
    bar=ttk.Frame(panel,name="actions",style="TR.TFrame")
    bar.pack(fill="x",pady=8)
    ttk.Label(panel,textvariable=status,style="TR.TLabel",wraplength=640).pack(anchor="w",pady=(0,8))
    tabs=ttk.Notebook(panel,name="tabs",style="TR.TNotebook")
    tabs.pack(fill="both",expand=True)
    trees={}
    for index,section in enumerate(SECTIONS):
        frame=ttk.Frame(tabs,name="section"+str(index),style="TR.TFrame")
        tabs.add(frame,text=section)
        tree=ttk.Treeview(frame,name="rows",columns=("indicator","value","scope"),show="headings",style="TR.Treeview")
        for key,label,width in (("indicator","Indicador",240),("value","Valor / rango declarado",330),("scope","Alcance",345)):
            tree.heading(key,text=label)
            tree.column(key,width=width,minwidth=150,stretch=True)
        tree.grid(row=0,column=0,sticky="nsew")
        y=ttk.Scrollbar(frame,orient="vertical",command=tree.yview)
        x=ttk.Scrollbar(frame,orient="horizontal",command=tree.xview)
        y.grid(row=0,column=1,sticky="ns")
        x.grid(row=1,column=0,sticky="ew")
        tree.configure(yscrollcommand=y.set,xscrollcommand=x.set)
        frame.columnconfigure(0,weight=1)
        frame.rowconfigure(0,weight=1)
        trees[section]=tree

    def render(report=None):
        for section,rows in view(report).items():
            tree=trees[section]
            tree.delete(*tree.get_children())
            for row in rows:
                tree.insert("","end",values=row)
        tabs.select(0)
        status.set("SIN DATOS · Sin expediente cargado." if report is None else
                   "DEMOSTRACIÓN SINTÉTICA · No son ingresos reales." if report["source"]=="synthetic" else
                   "DATOS IMPORTADOS · Declarados; sin verificación independiente.")

    def review(path=None):
        try:
            render(load(path))
        except (OSError,ValueError,TypeError,KeyError,RuntimeError):
            render()
            status.set("IMPORTACIÓN RECHAZADA · Se limpiaron los datos; revise esquema, origen y ámbito.")

    def choose():
        path=filedialog.askopenfilename(parent=root,filetypes=[("Expediente JSON","*.json")])
        if path:
            review(path)

    for name,label,action in (("example","Demostración",review),("import","Importar expediente",choose),
                              ("clear","Limpiar",render)):
        ttk.Button(bar,name=name,text=label,command=action,style="TR.TButton").pack(side="left",padx=(0,6))
    render()
    return root,trees,status


def launch(parent=None):
    root,_,_=create_window(parent)
    if parent is None:
        root.mainloop()
    else:
        root.transient(parent)
        root.grab_set()
        parent.wait_window(root)
    return 0


def gui_check():
    root,trees,status=create_window()
    try:
        root.update_idletasks()
        if not status.get().startswith("SIN DATOS"):
            raise ValueError("El panel inició con datos inesperados.")
        root.nametowidget("panel.actions.example").invoke()
        root.update_idletasks()
        if not status.get().startswith("DEMOSTRACIÓN"):
            raise ValueError("Etiqueta de demostración ausente.")
        rows=[trees["Economía"].item(i,"values") for i in trees["Economía"].get_children()]
        if not any(r[0]=="Excedente valorado" and r[1].startswith("490.00 COP") for r in rows):
            raise ValueError("La vista económica no coincide con el ejemplo.")
        root.nametowidget("panel.actions.clear").invoke()
        if not status.get().startswith("SIN DATOS") or len(trees["Economía"].get_children())!=1:
            raise ValueError("No se limpiaron los datos.")
        return {"treasury_gui_available":True,"example_and_clear_passed":True,"operational_authorization":False}
    finally:
        root.destroy()
