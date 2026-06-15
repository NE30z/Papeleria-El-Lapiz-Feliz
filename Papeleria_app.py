"""
║      Requiere: pip install customtkinter mysql-connector-python

"""

import customtkinter as ctk
import mysql.connector
from mysql.connector import Error
import hashlib
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox

# ── Tema claro verde agua ──────────────────────────────────────
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")

# Paleta de colores
TEAL        = "#0D9488"       # Verde agua principal
TEAL_DARK   = "#0F766E"       # Verde agua oscuro (hover)
TEAL_LIGHT  = "#CCFBF1"       # Verde agua muy claro (fondos)
TEAL_MID    = "#99F6E4"       # Verde agua medio
MINT        = "#F0FDFA"       # Fondo general (casi blanco con tinte)
WHITE       = "#FFFFFF"
CARD_BG     = "#FFFFFF"
SIDE_BG     = "#134E4A"       # Sidebar verde oscuro
SIDE_HOVER  = "#1A5C58"
TEXT_DARK   = "#134E4A"       # Texto principal
TEXT_MED    = "#4B7A76"       # Texto secundario
TEXT_LIGHT  = "#F0FDFA"       # Texto sobre fondo oscuro
TEXT_MUTED  = "#7F9F9C"
ACCENT      = "#F59E0B"       # Ámbar / naranja para destacar
GREEN_OK    = "#059669"
RED_ERR     = "#DC2626"
BLUE_INFO   = "#0EA5E9"
BORDER      = "#D1FAF5"       # Borde sutil

FONT_H1   = ("Georgia", 20, "bold")
FONT_H2   = ("Georgia", 14, "bold")
FONT_B    = ("Trebuchet MS", 12)
FONT_SM   = ("Trebuchet MS", 11)
FONT_XS   = ("Trebuchet MS", 10)
FONT_MONO = ("Consolas", 11)

# ── DB Config ────────────────────────────────────────────────
DB_CONFIG = {
    "host":     "localhost",
    "user":     "root",
    "password": "root",
    "database": "Papeleria",
    "charset":  "utf8mb4",
}


def conectar():
    return mysql.connector.connect(**DB_CONFIG)


def query(sql, params=(), fetch=False):
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        if fetch:
            rows = cur.fetchall()
            cols = [d[0] for d in cur.description]
            conn.commit()
            return rows, cols
        conn.commit()
        return cur.lastrowid if cur.lastrowid else cur.rowcount
    except Error as e:
        conn.rollback()
        raise e
    finally:
        cur.close()
        conn.close()


def sha256(t):
    return hashlib.sha256(t.encode()).hexdigest()


# ════════════════════════════════════════════════════════════
#  SESIÓN ACTIVA  (usuario logueado)
# ════════════════════════════════════════════════════════════

class Sesion:
    """Datos del empleado que inició sesión."""
    id_empleado : int   = None
    nombre      : str   = ""
    puesto      : str   = ""   # Dueño | Encargado | Cajero | Ayudante

    # ── Módulos visibles en sidebar por puesto ────────────────
    MODULOS_PERMITIDOS = {
        "Dueño"    : ["dashboard","productos","clientes","empleados",
                      "proveedores","ventas","compras","reportes"],
        "Encargado": ["dashboard","productos","clientes",
                      "proveedores","ventas","compras","reportes"],
        # encargado NO ve "empleados" — solo dueño puede gestionar personal
        "Cajero"   : ["dashboard","productos","clientes","ventas"],
        "Ayudante" : ["dashboard","productos","ventas"],
    }

    # ── Acciones permitidas por puesto ────────────────────────
    # Descripción de cada acción:
    #   crear              → agregar registros nuevos
    #   editar             → modificar registros existentes
    #   eliminar           → dar de baja / desactivar registros
    #   cancelar           → cancelar ventas
    #   reportes           → acceder al módulo de reportes
    #   gestionar_empleados→ alta, baja y edición de empleados (SOLO dueño)
    #   alta_empleado      → dar de ALTA nuevos empleados (SOLO dueño)
    #   baja_empleado      → dar de BAJA empleados (SOLO dueño)
    #   reset_contrasena   → cambiar contraseña de OTRO empleado (SOLO dueño)
    #   cambiar_precios    → modificar precio de compra/venta de productos
    #   ver_compras        → acceder al módulo de compras a proveedores
    #   ver_gastos_kpi     → ver KPI de gastos en el dashboard
    ACCIONES_PERMITIDAS = {
        "Dueño"    : {"crear","editar","eliminar","cancelar","reportes",
                      "gestionar_empleados","alta_empleado","baja_empleado",
                      "reset_contrasena","cambiar_precios","ver_compras",
                      "ver_gastos_kpi"},
        "Encargado": {"crear","editar","cancelar","reportes",
                      "cambiar_precios","ver_compras"},
        "Cajero"   : {"crear","cancelar"},
        "Ayudante" : {"crear"},
    }

    @classmethod
    def iniciar(cls, id_emp, nombre, puesto):
        cls.id_empleado = id_emp
        cls.nombre      = nombre
        cls.puesto      = puesto

    @classmethod
    def cerrar(cls):
        cls.id_empleado = None
        cls.nombre      = ""
        cls.puesto      = ""

    @classmethod
    def puede(cls, accion: str) -> bool:
        return accion in cls.ACCIONES_PERMITIDAS.get(cls.puesto, set())

    @classmethod
    def modulos(cls):
        return cls.MODULOS_PERMITIDOS.get(cls.puesto, [])

    @classmethod
    def activa(cls) -> bool:
        return cls.id_empleado is not None


# ════════════════════════════════════════════════════════════
#  WIDGETS REUTILIZABLES
# ════════════════════════════════════════════════════════════

class StyledTable(tk.Frame):
    """Tabla con scroll, colores alternados estilo teal."""
    def __init__(self, master, columns, **kw):
        super().__init__(master, bg=WHITE, **kw)
        style = ttk.Style()
        style.theme_use("default")
        style.configure("T.Treeview",
            background=WHITE,
            foreground=TEXT_DARK,
            fieldbackground=WHITE,
            rowheight=30,
            font=FONT_SM,
            borderwidth=0)
        style.configure("T.Treeview.Heading",
            background=TEAL_LIGHT,
            foreground=TEAL_DARK,
            font=("Trebuchet MS", 11, "bold"),
            relief="flat",
            padding=6)
        style.map("T.Treeview",
            background=[("selected", TEAL_LIGHT)],
            foreground=[("selected", TEAL_DARK)])
        style.layout("T.Treeview", [
            ("T.Treeview.treearea", {"sticky": "nswe"})
        ])

        self.tv = ttk.Treeview(self, columns=columns, show="headings",
                                style="T.Treeview", selectmode="browse")
        for col in columns:
            self.tv.heading(col, text=col.replace("_", " ").title())
            self.tv.column(col, anchor="w", width=120, minwidth=60)

        vsb = ttk.Scrollbar(self, orient="vertical", command=self.tv.yview)
        hsb = ttk.Scrollbar(self, orient="horizontal", command=self.tv.xview)
        self.tv.configure(yscroll=vsb.set, xscroll=hsb.set)

        self.tv.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

    def cargar(self, rows):
        self.tv.delete(*self.tv.get_children())
        for i, row in enumerate(rows):
            tag = "odd" if i % 2 else "even"
            self.tv.insert("", "end",
                values=[str(v) if v is not None else "—" for v in row],
                tags=(tag,))
        self.tv.tag_configure("odd",  background="#F0FDFA")
        self.tv.tag_configure("even", background=WHITE)

    def seleccionado(self):
        sel = self.tv.selection()
        if sel:
            return self.tv.item(sel[0])["values"]
        return None


class Card(ctk.CTkFrame):
    """Tarjeta blanca con borde sutil."""
    def __init__(self, master, title="", icon="", **kw):
        super().__init__(master, fg_color=WHITE, corner_radius=12,
                         border_width=1, border_color=BORDER, **kw)
        if title:
            hdr = ctk.CTkFrame(self, fg_color=TEAL_LIGHT, corner_radius=10,
                                height=38)
            hdr.pack(fill="x")
            hdr.pack_propagate(False)
            lbl_text = f"{icon}  {title}" if icon else title
            ctk.CTkLabel(hdr, text=lbl_text, font=FONT_H2,
                         text_color=TEAL_DARK).pack(side="left", padx=14,
                                                    pady=8)


class Pill(ctk.CTkFrame):
    """Etiqueta redondeada tipo badge."""
    def __init__(self, master, text, color=TEAL, **kw):
        super().__init__(master, fg_color=color, corner_radius=20,
                         height=24, **kw)
        ctk.CTkLabel(self, text=text, font=FONT_XS,
                     text_color=WHITE).pack(padx=10, pady=2)


class FormDialog(ctk.CTkToplevel):
    """Ventana modal de formulario — estilo claro."""
    def __init__(self, master, title, fields):
        super().__init__(master)
        self.title(title)
        h = min(80 + len(fields) * 62, 640)
        self.geometry(f"480x{h}")
        self.configure(fg_color=MINT)
        self.grab_set()
        self.result = None
        self.entries = {}

        # Header
        hdr = ctk.CTkFrame(self, fg_color=TEAL, corner_radius=0, height=56)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        ctk.CTkLabel(hdr, text=title, font=FONT_H2,
                     text_color=WHITE).pack(side="left", padx=20, pady=14)

        form = ctk.CTkFrame(self, fg_color=WHITE, corner_radius=10,
                             border_width=1, border_color=BORDER)
        form.pack(fill="both", expand=True, padx=20, pady=12)

        for label, key, *opts in fields:
            row = ctk.CTkFrame(form, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=5)
            ctk.CTkLabel(row, text=label, width=140, anchor="w",
                         font=FONT_SM, text_color=TEXT_MED).pack(side="left")
            if opts and isinstance(opts[0], list):
                var = ctk.StringVar(value=opts[0][0] if opts[0] else "")
                w = ctk.CTkOptionMenu(row, variable=var,
                                      values=opts[0] if opts[0] else [""],
                                      width=220,
                                      fg_color=TEAL_LIGHT,
                                      button_color=TEAL,
                                      button_hover_color=TEAL_DARK,
                                      text_color=TEXT_DARK)
                w.pack(side="left")
                self.entries[key] = var
            else:
                show = "*" if "contraseña" in label.lower() else ""
                w = ctk.CTkEntry(row, width=220, show=show,
                                 fg_color=TEAL_LIGHT,
                                 border_color=TEAL_MID,
                                 text_color=TEXT_DARK)
                w.pack(side="left")
                self.entries[key] = w

        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.pack(pady=10)
        ctk.CTkButton(btns, text="✔  Guardar",
                      fg_color=GREEN_OK, hover_color="#047857",
                      font=FONT_SM, width=130,
                      command=self._ok).pack(side="left", padx=8)
        ctk.CTkButton(btns, text="✘  Cancelar",
                      fg_color=RED_ERR, hover_color="#B91C1C",
                      font=FONT_SM, width=130,
                      command=self.destroy).pack(side="left", padx=8)

    def _ok(self):
        self.result = {k: v.get() for k, v in self.entries.items()}
        self.destroy()

    def get(self):
        self.wait_window()
        return self.result


# ════════════════════════════════════════════════════════════
#  PANEL BASE
# ════════════════════════════════════════════════════════════

class BasePanel(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color=MINT)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

    def mostrar_error(self, e):
        messagebox.showerror("Error de base de datos", str(e))

    def notificar(self, msg, ok=True):
        if ok:
            messagebox.showinfo("✔  Operación exitosa", msg)
        else:
            messagebox.showerror("Error", msg)

    def _page_title(self, parent, icon, title, subtitle=""):
        hdr = ctk.CTkFrame(parent, fg_color="transparent")
        hdr.pack(fill="x", padx=24, pady=(20, 8))
        left = ctk.CTkFrame(hdr, fg_color="transparent")
        left.pack(side="left")
        ctk.CTkLabel(left, text=f"{icon}  {title}", font=FONT_H1,
                     text_color=TEXT_DARK).pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(left, text=subtitle, font=FONT_XS,
                         text_color=TEXT_MUTED).pack(anchor="w")
        return hdr


# ════════════════════════════════════════════════════════════
#  PANEL DASHBOARD
# ════════════════════════════════════════════════════════════

class DashboardPanel(BasePanel):
    def __init__(self, master):
        super().__init__(master)
        self._build()

    def _build(self):
        hdr = self._page_title(self, "📊", "Dashboard",
                               "Resumen general del negocio")
        ctk.CTkButton(hdr, text="↻  Actualizar", width=130,
                      fg_color=TEAL, hover_color=TEAL_DARK,
                      font=FONT_SM,
                      command=self._cargar_kpis).pack(side="right")

        self.kpi_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.kpi_frame.pack(fill="x", padx=24, pady=(0, 12))

        cols_frame = ctk.CTkFrame(self, fg_color="transparent")
        cols_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        cols_frame.grid_columnconfigure((0, 1), weight=1)
        cols_frame.grid_rowconfigure(0, weight=1)

        c1 = Card(cols_frame, title="Productos con stock bajo", icon="⚠")
        c1.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.tbl_stock = StyledTable(c1,
            ["codigo", "nombre", "stock_actual", "stock_minimo", "faltante"])
        self.tbl_stock.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        c2 = Card(cols_frame, title="Productos más vendidos", icon="🏆")
        c2.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        self.tbl_top = StyledTable(c2,
            ["codigo", "nombre", "unidades", "ingresos"])
        self.tbl_top.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self._cargar_kpis()

    def _kpi_card(self, parent, col, icon, label, valor, color):
        f = ctk.CTkFrame(parent, fg_color=WHITE, corner_radius=14,
                         border_width=2, border_color=color)
        f.grid(row=0, column=col, sticky="ew", padx=5, pady=4)
        parent.grid_columnconfigure(col, weight=1)

        accent_bar = ctk.CTkFrame(f, fg_color=color, height=4, corner_radius=2)
        accent_bar.pack(fill="x")

        ctk.CTkLabel(f, text=icon, font=("Segoe UI Emoji", 28)).pack(pady=(10, 2))
        ctk.CTkLabel(f, text=valor, font=("Georgia", 19, "bold"),
                     text_color=color).pack()
        ctk.CTkLabel(f, text=label, font=FONT_XS,
                     text_color=TEXT_MED).pack(pady=(0, 12))

    def _cargar_kpis(self):
        for w in self.kpi_frame.winfo_children():
            w.destroy()
        try:
            v_hoy = query(
                "SELECT COUNT(*), IFNULL(SUM(total),0) FROM venta "
                "WHERE estado='pagada' AND DATE(fecha_venta)=CURDATE()",
                fetch=True)[0]
            total_prod = query(
                "SELECT COUNT(*) FROM producto WHERE activo=1",
                fetch=True)[0][0][0]
            clientes = query(
                "SELECT COUNT(*) FROM cliente WHERE activo=1",
                fetch=True)[0][0][0]
            stock_bajo = query(
                "SELECT COUNT(*) FROM producto "
                "WHERE activo=1 AND stock_actual <= stock_minimo",
                fetch=True)[0][0][0]

            num_v, monto_v = v_hoy[0] if v_hoy else (0, 0)
            self._kpi_card(self.kpi_frame, 0, "🛒",
                           "Ventas hoy",   str(num_v),           TEAL)
            self._kpi_card(self.kpi_frame, 1, "💰",
                           "Ingresos hoy",
                           f"${float(monto_v or 0):,.2f}",       GREEN_OK)
            self._kpi_card(self.kpi_frame, 2, "📦",
                           "Productos",   str(total_prod),        BLUE_INFO)
            self._kpi_card(self.kpi_frame, 3, "⚠",
                           "Stock bajo",  str(stock_bajo),        ACCENT)
            self._kpi_card(self.kpi_frame, 4, "👤",
                           "Clientes",    str(clientes),          "#7C3AED")

            # KPI de gastos solo para dueño/encargado
            if Sesion.puede("ver_gastos_kpi"):
                gasto_mes, _ = query(
                    "SELECT IFNULL(SUM(monto),0) FROM gasto "
                    "WHERE MONTH(fecha)=MONTH(CURDATE()) "
                    "AND YEAR(fecha)=YEAR(CURDATE())",
                    fetch=True)
                g = float(gasto_mes[0][0]) if gasto_mes else 0
                self._kpi_card(self.kpi_frame, 5, "💸",
                               "Gastos mes", f"${g:,.2f}", RED_ERR)

            rows_s, _ = query(
                "SELECT p.codigo, p.nombre, p.stock_actual, p.stock_minimo, "
                "(p.stock_minimo - p.stock_actual) AS faltante "
                "FROM producto p "
                "WHERE p.activo=1 AND p.stock_actual <= p.stock_minimo "
                "ORDER BY faltante DESC LIMIT 20",
                fetch=True)
            self.tbl_stock.cargar(rows_s)

            rows_t, _ = query(
                "SELECT p.codigo, p.nombre, "
                "SUM(dv.cantidad) AS unidades, SUM(dv.subtotal) AS ingresos "
                "FROM detalle_venta dv "
                "JOIN venta v ON v.id_venta=dv.id_venta AND v.estado='pagada' "
                "JOIN producto p ON p.id_producto=dv.id_producto "
                "GROUP BY p.id_producto ORDER BY unidades DESC LIMIT 10",
                fetch=True)
            self.tbl_top.cargar(rows_t)

        except Error as e:
            self.mostrar_error(e)


# ════════════════════════════════════════════════════════════
#  PANEL GENÉRICO CRUD
# ════════════════════════════════════════════════════════════

class CRUDPanel(BasePanel):
    TITLE    = "Tabla"
    ICON     = "📋"
    SUBTITLE = ""
    COLS     = []
    SQL_LIST = ""
    SQL_INACT = ""

    def __init__(self, master):
        super().__init__(master)
        self._build()

    def _build(self):
        hdr = self._page_title(self, self.ICON, self.TITLE, self.SUBTITLE)

        btn_bar = ctk.CTkFrame(hdr, fg_color="transparent")
        btn_bar.pack(side="right")

        self._search_var = ctk.StringVar()
        self._search_var.trace_add("write", lambda *_: self._cargar())
        ctk.CTkEntry(btn_bar, placeholder_text="🔍  Buscar…",
                     textvariable=self._search_var, width=190,
                     fg_color=WHITE, border_color=TEAL_MID,
                     text_color=TEXT_DARK).pack(side="left", padx=6)

        def btn(text, color, hover, cmd, permiso=None):
            if permiso and not Sesion.puede(permiso):
                return  # ocultar si no tiene permiso
            ctk.CTkButton(btn_bar, text=text, width=110,
                          fg_color=color, hover_color=hover,
                          font=FONT_SM, command=cmd).pack(side="left", padx=3)

        btn("＋  Nuevo",   GREEN_OK, "#047857", self._nuevo,    "crear")
        btn("✎  Editar",   BLUE_INFO, "#0284C7", self._editar,  "editar")
        btn("🗑  Dar baja", RED_ERR, "#B91C1C", self._eliminar, "eliminar")
        ctk.CTkButton(btn_bar, text="↻", width=38,
                      fg_color=TEAL_LIGHT, hover_color=TEAL_MID,
                      text_color=TEAL_DARK,
                      command=self._cargar).pack(side="left", padx=3)

        card = Card(self)
        card.pack(fill="both", expand=True, padx=24, pady=(4, 20))
        self.tabla = StyledTable(card, self.COLS)
        self.tabla.pack(fill="both", expand=True, padx=10, pady=10)

        self._cargar()

    def _cargar(self):
        try:
            rows, _ = query(self.SQL_LIST, fetch=True)
            term = self._search_var.get().lower()
            if term:
                rows = [r for r in rows
                        if any(term in str(v).lower() for v in r)]
            self.tabla.cargar(rows)
        except Error as e:
            self.mostrar_error(e)

    def _nuevo(self):
        if self.form_crear():
            self._cargar()

    def _editar(self):
        fila = self.tabla.seleccionado()
        if not fila:
            messagebox.showwarning("Sin selección",
                                   "Selecciona un registro primero.")
            return
        if self.form_editar(fila):
            self._cargar()

    def _eliminar(self):
        fila = self.tabla.seleccionado()
        if not fila:
            messagebox.showwarning("Sin selección",
                                   "Selecciona un registro primero.")
            return
        if self.SQL_INACT and messagebox.askyesno(
                "Confirmar baja",
                f"¿Dar de baja el registro con ID {fila[0]}?"):
            try:
                query(self.SQL_INACT, (fila[0],))
                self.notificar("Registro desactivado correctamente.")
                self._cargar()
            except Error as e:
                self.mostrar_error(e)

    def form_crear(self):  pass
    def form_editar(self, fila): pass


# ════════════════════════════════════════════════════════════
#  PANEL PRODUCTOS
# ════════════════════════════════════════════════════════════

class ProductosPanel(CRUDPanel):
    TITLE    = "Productos"
    ICON     = "📦"
    SUBTITLE = "Catálogo de artículos e inventario"
    COLS     = ["id", "código", "nombre", "categoría", "proveedor",
                "p.compra", "p.venta", "stock", "mínimo"]
    SQL_LIST = (
        "SELECT p.id_producto, p.codigo, p.nombre, cat.nombre, prov.nombre, "
        "p.precio_compra, p.precio_venta, p.stock_actual, p.stock_minimo "
        "FROM producto p "
        "JOIN categoria cat  ON cat.id_categoria  = p.id_categoria "
        "JOIN proveedor prov ON prov.id_proveedor = p.id_proveedor "
        "WHERE p.activo=1 ORDER BY p.nombre"
    )
    SQL_INACT = "UPDATE producto SET activo=0 WHERE id_producto=%s"

    def _get_cats(self):
        rows, _ = query(
            "SELECT id_categoria, nombre FROM categoria WHERE activo=1",
            fetch=True)
        return {r[1]: r[0] for r in rows}

    def _get_provs(self):
        rows, _ = query(
            "SELECT id_proveedor, nombre FROM proveedor WHERE activo=1",
            fetch=True)
        return {r[1]: r[0] for r in rows}

    def form_crear(self):
        cats = self._get_cats()
        provs = self._get_provs()
        dlg = FormDialog(self, "Nuevo Producto", [
            ("Código único",  "codigo"),
            ("Nombre",        "nombre"),
            ("Descripción",   "descripcion"),
            ("Precio compra", "precio_compra"),
            ("Precio venta",  "precio_venta"),
            ("Stock inicial", "stock_actual"),
            ("Stock mínimo",  "stock_minimo"),
            ("Categoría",     "id_categoria", list(cats.keys())),
            ("Proveedor",     "id_proveedor", list(provs.keys())),
        ])
        d = dlg.get()
        if not d: return None
        try:
            query(
                "INSERT INTO producto (codigo, nombre, descripcion, "
                "precio_compra, precio_venta, stock_actual, stock_minimo, "
                "id_categoria, id_proveedor) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (d["codigo"], d["nombre"], d["descripcion"],
                 float(d["precio_compra"]), float(d["precio_venta"]),
                 int(d["stock_actual"]), int(d["stock_minimo"]),
                 cats[d["id_categoria"]], provs[d["id_proveedor"]]))
            self.notificar("Producto creado correctamente.")
            return d
        except Error as e:
            self.mostrar_error(e)

    def form_editar(self, fila):
        cats = self._get_cats()
        provs = self._get_provs()
        # Solo admin/encargado pueden cambiar precios
        puede_precios = Sesion.puede("cambiar_precios")
        campos = [
            ("Nombre",        "nombre"),
            ("Descripción",   "descripcion"),
            ("Stock mínimo",  "stock_minimo"),
            ("Categoría",     "id_categoria", list(cats.keys())),
            ("Proveedor",     "id_proveedor", list(provs.keys())),
        ]
        if puede_precios:
            campos.insert(2, ("Precio compra", "precio_compra"))
            campos.insert(3, ("Precio venta",  "precio_venta"))

        dlg = FormDialog(self, "Editar Producto", campos)
        self.wait_window(dlg)
        d = dlg.result
        if not d: return None
        try:
            if puede_precios:
                query(
                    "UPDATE producto SET nombre=%s, descripcion=%s, "
                    "precio_compra=%s, precio_venta=%s, stock_minimo=%s, "
                    "id_categoria=%s, id_proveedor=%s "
                    "WHERE id_producto=%s",
                    (d["nombre"], d["descripcion"],
                     float(d["precio_compra"]), float(d["precio_venta"]),
                     int(d["stock_minimo"]),
                     cats[d["id_categoria"]], provs[d["id_proveedor"]], fila[0]))
            else:
                query(
                    "UPDATE producto SET nombre=%s, descripcion=%s, "
                    "stock_minimo=%s, id_categoria=%s, id_proveedor=%s "
                    "WHERE id_producto=%s",
                    (d["nombre"], d["descripcion"],
                     int(d["stock_minimo"]),
                     cats[d["id_categoria"]], provs[d["id_proveedor"]], fila[0]))
            self.notificar("Producto actualizado.")
            return d
        except Error as e:
            self.mostrar_error(e)


# ════════════════════════════════════════════════════════════
#  PANEL CLIENTES
# ════════════════════════════════════════════════════════════

class ClientesPanel(CRUDPanel):
    TITLE    = "Clientes"
    ICON     = "👤"
    SUBTITLE = "Directorio de clientes registrados"
    COLS     = ["id", "nombre", "apellidos", "teléfono", "email", "tipo", "activo"]
    SQL_LIST = (
        "SELECT id_cliente, nombre, apellidos, telefono, email, tipo, "
        "IF(activo,'Sí','No') FROM cliente ORDER BY nombre"
    )
    SQL_INACT = "UPDATE cliente SET activo=0 WHERE id_cliente=%s"

    def form_crear(self):
        dlg = FormDialog(self, "Nuevo Cliente", [
            ("Nombre",    "nombre"),
            ("Apellidos", "apellidos"),
            ("Teléfono",  "telefono"),
            ("Email",     "email"),
            ("Tipo",      "tipo",
             ["publico_general", "estudiante", "mayorista", "escuela"]),
        ])
        d = dlg.get()
        if not d: return None
        try:
            query(
                "INSERT INTO cliente (nombre, apellidos, telefono, email, tipo) "
                "VALUES (%s,%s,%s,%s,%s)",
                (d["nombre"], d["apellidos"], d["telefono"],
                 d["email"], d["tipo"]))
            self.notificar("Cliente creado.")
            return d
        except Error as e:
            self.mostrar_error(e)

    def form_editar(self, fila):
        dlg = FormDialog(self, "Editar Cliente", [
            ("Nombre",    "nombre"),
            ("Apellidos", "apellidos"),
            ("Teléfono",  "telefono"),
            ("Email",     "email"),
            ("Tipo",      "tipo",
             ["publico_general", "estudiante", "mayorista", "escuela"]),
        ])
        self.wait_window(dlg)
        d = dlg.result
        if not d: return None
        try:
            query(
                "UPDATE cliente SET nombre=%s, apellidos=%s, telefono=%s, "
                "email=%s, tipo=%s WHERE id_cliente=%s",
                (d["nombre"], d["apellidos"], d["telefono"],
                 d["email"], d["tipo"], fila[0]))
            self.notificar("Cliente actualizado.")
            return d
        except Error as e:
            self.mostrar_error(e)


# ════════════════════════════════════════════════════════════
#  PANEL EMPLEADOS
# ════════════════════════════════════════════════════════════

class EmpleadosPanel(BasePanel):
    """
    Gestión de empleados — EXCLUSIVO para el dueño.
    Permite: alta, baja, editar datos, resetear contraseña.
    Los encargados/cajeros/ayudantes NO ven este módulo.
    """
    ICONOS_PUESTO = {
        "Dueño":     "👑",
        "Encargado": "🔑",
        "Cajero":    "🧾",
        "Ayudante":  "🛠",
    }
    COLOR_PUESTO = {
        "Dueño":     "#7C3AED",
        "Encargado": TEAL,
        "Cajero":    GREEN_OK,
        "Ayudante":  ACCENT,
    }

    def __init__(self, master):
        super().__init__(master)
        # Doble verificación: aunque el sidebar ya oculta el módulo,
        # si alguien llega aquí sin permiso ve pantalla bloqueada.
        if not Sesion.puede("gestionar_empleados"):
            self._pantalla_bloqueada()
            return
        self._build()

    def _pantalla_bloqueada(self):
        f = ctk.CTkFrame(self, fg_color=WHITE, corner_radius=20,
                         border_width=1, border_color=BORDER)
        f.place(relx=0.5, rely=0.5, anchor="center",
                relwidth=0.5, relheight=0.4)
        ctk.CTkLabel(f, text="🔒", font=("Segoe UI Emoji", 54)).pack(pady=(30,6))
        ctk.CTkLabel(f, text="Acceso Restringido",
                     font=FONT_H1, text_color=TEXT_DARK).pack()
        ctk.CTkLabel(f,
            text=f"El rol  «{Sesion.puesto}»  no puede\ngestionar empleados.",
            font=FONT_SM, text_color=TEXT_MUTED, justify="center").pack(pady=8)
        ctk.CTkLabel(f, text="Solo el dueño tiene acceso a este módulo.",
                     font=FONT_XS, text_color=TEXT_MUTED).pack()

    def _build(self):
        # ── Encabezado ────────────────────────────────────────
        hdr = self._page_title(self, "🧑‍💼", "Gestión de Empleados",
                               "Solo el dueño puede administrar al personal")

        btn_bar = ctk.CTkFrame(hdr, fg_color="transparent")
        btn_bar.pack(side="right")

        self._q = ctk.StringVar()
        ctk.CTkEntry(btn_bar, placeholder_text="🔍  Buscar…",
                     textvariable=self._q,
                     width=190, fg_color=WHITE, border_color=TEAL_MID,
                     text_color=TEXT_DARK).pack(side="left", padx=6)
        self._q.trace_add("write", lambda *_: self._cargar())

        for txt, color, hover, cmd in [
            ("＋  Alta empleado",  GREEN_OK,   "#047857", self._alta),
            ("✎  Editar datos",    BLUE_INFO,  "#0284C7", self._editar),
            ("🔑  Reset contraseña", ACCENT,   "#D97706", self._reset_pass),
            ("🚫  Dar de baja",    RED_ERR,    "#B91C1C", self._baja),
            ("✅  Reactivar",      TEAL,       TEAL_DARK, self._reactivar),
        ]:
            ctk.CTkButton(btn_bar, text=txt, width=130,
                          fg_color=color, hover_color=hover,
                          font=FONT_SM, command=cmd).pack(side="left", padx=3)

        ctk.CTkButton(btn_bar, text="↻", width=38,
                      fg_color=TEAL_LIGHT, hover_color=TEAL_MID,
                      text_color=TEAL_DARK,
                      command=self._cargar).pack(side="left", padx=3)

        # ── Tabla principal ───────────────────────────────────
        card = Card(self)
        card.pack(fill="both", expand=True, padx=24, pady=(4, 8))
        self.tabla = StyledTable(card,
            ["id", "nombre", "apellidos", "puesto",
             "teléfono", "usuario", "activo", "ingreso"])
        self.tabla.pack(fill="both", expand=True, padx=10, pady=(0,6))

        # ── Leyenda de roles ──────────────────────────────────
        leyenda = ctk.CTkFrame(self, fg_color="transparent")
        leyenda.pack(fill="x", padx=24, pady=(0,14))
        ctk.CTkLabel(leyenda, text="Roles:", font=FONT_XS,
                     text_color=TEXT_MUTED).pack(side="left", padx=(0,6))
        for puesto, color in self.COLOR_PUESTO.items():
            icono = self.ICONOS_PUESTO[puesto]
            badge = ctk.CTkFrame(leyenda, fg_color=color,
                                 corner_radius=20, height=22)
            badge.pack(side="left", padx=3)
            ctk.CTkLabel(badge,
                text=f"  {icono} {puesto.capitalize()}  ",
                font=FONT_XS, text_color=WHITE).pack(padx=4, pady=2)

        self._cargar()

    # ── Carga de tabla ────────────────────────────────────────
    def _cargar(self):
        try:
            rows, _ = query(
                "SELECT id_empleado, nombre, apellidos, puesto, "
                "IFNULL(telefono,'—'), usuario, "
                "IF(activo,'✅ Activo','🚫 Baja'), "
                "IFNULL(DATE_FORMAT(fecha_ingreso,'%d/%m/%Y'),'—') "
                "FROM empleado ORDER BY activo DESC, apellidos",
                fetch=True)
            term = self._q.get().lower()
            if term:
                rows = [r for r in rows
                        if any(term in str(v).lower() for v in r)]
            self.tabla.cargar(rows)
        except Error as e:
            self.mostrar_error(e)

    def _seleccion(self):
        fila = self.tabla.seleccionado()
        if not fila:
            messagebox.showwarning("Sin selección",
                                   "Selecciona un empleado primero.")
        return fila

    # ── Alta de empleado ──────────────────────────────────────
    def _alta(self):
        dlg = FormDialog(self, "➕  Alta de Empleado — Solo Dueño", [
            ("Nombre *",          "nombre"),
            ("Apellidos *",       "apellidos"),
            ("Puesto *",          "puesto",
             ["Cajero", "Ayudante", "Encargado", "Dueño"]),
            ("Teléfono",          "telefono"),
            ("Usuario (login) *", "usuario"),
            ("Contraseña *",      "contrasena"),
            ("Fecha ingreso",     "fecha_ingreso"),
        ])
        d = dlg.get()
        if not d: return
        if not d["nombre"] or not d["usuario"] or not d["contrasena"]:
            messagebox.showerror("Error",
                "Nombre, usuario y contraseña son obligatorios.")
            return
        if len(d["contrasena"]) < 6:
            messagebox.showerror("Error",
                "La contraseña debe tener al menos 6 caracteres.")
            return
        try:
            query(
                "INSERT INTO empleado "
                "(nombre, apellidos, puesto, telefono, usuario, "
                "contrasena, fecha_ingreso) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (d["nombre"].strip(), d["apellidos"].strip(),
                 d["puesto"], d["telefono"] or None,
                 d["usuario"].strip(), sha256(d["contrasena"]),
                 d["fecha_ingreso"] or None))
            messagebox.showinfo("✔  Empleado dado de alta",
                f"Se creó el usuario  «{d['usuario']}»\n"
                f"Puesto: {d['puesto'].capitalize()}")
            self._cargar()
        except Error as e:
            self.mostrar_error(e)

    # ── Editar datos del empleado ─────────────────────────────
    def _editar(self):
        fila = self._seleccion()
        if not fila: return
        id_emp  = fila[0]
        # Cargar datos actuales para pre-rellenar
        rows, _ = query(
            "SELECT nombre, apellidos, puesto, telefono, "
            "IFNULL(DATE_FORMAT(fecha_ingreso,'%Y-%m-%d'),'') "
            "FROM empleado WHERE id_empleado=%s",
            (id_emp,), fetch=True)
        if not rows: return
        actual = rows[0]

        dlg = FormDialog(self, f"✎  Editar Empleado — ID {id_emp}", [
            ("Nombre",        "nombre"),
            ("Apellidos",     "apellidos"),
            ("Puesto",        "puesto",
             ["Cajero", "Ayudante", "Encargado", "Dueño"]),
            ("Teléfono",      "telefono"),
            ("Fecha ingreso", "fecha_ingreso"),
        ])
        # Pre-rellenar con valores actuales
        for key, val in zip(
                ["nombre","apellidos","telefono","fecha_ingreso"],
                [actual[0], actual[1], actual[3] or "", actual[4]]):
            w = dlg.entries.get(key)
            if w and hasattr(w, "insert"):
                w.insert(0, val)
        puesto_var = dlg.entries.get("puesto")
        if puesto_var: puesto_var.set(actual[2])

        self.wait_window(dlg)
        d = dlg.result
        if not d: return
        try:
            query(
                "UPDATE empleado SET nombre=%s, apellidos=%s, "
                "puesto=%s, telefono=%s, fecha_ingreso=%s "
                "WHERE id_empleado=%s",
                (d["nombre"].strip(), d["apellidos"].strip(),
                 d["puesto"], d["telefono"] or None,
                 d["fecha_ingreso"] or None, id_emp))
            messagebox.showinfo("✔  Datos actualizados",
                f"Empleado ID {id_emp} actualizado correctamente.")
            self._cargar()
        except Error as e:
            self.mostrar_error(e)

    # ── Dar de baja ───────────────────────────────────────────
    def _baja(self):
        fila = self._seleccion()
        if not fila: return
        id_emp = fila[0]

        # No puede darse de baja a sí mismo
        if id_emp == Sesion.id_empleado:
            messagebox.showerror("No permitido",
                "No puedes darte de baja a ti mismo.")
            return
        # Confirmar con nombre
        nombre = f"{fila[1]} {fila[2]}"
        if not messagebox.askyesno(
                "🚫  Confirmar Baja",
                f"¿Dar de baja a:\n\n{nombre}  ({fila[3]})\n\n"
                "Esta persona ya NO podrá iniciar sesión."):
            return
        try:
            query("UPDATE empleado SET activo=0, fecha_baja=CURDATE() "
                  "WHERE id_empleado=%s", (id_emp,))
            messagebox.showinfo("✔  Baja registrada",
                f"{nombre} fue dado de baja.")
            self._cargar()
        except Error as e:
            self.mostrar_error(e)

    # ── Reactivar ─────────────────────────────────────────────
    def _reactivar(self):
        fila = self._seleccion()
        if not fila: return
        id_emp = fila[0]
        nombre = f"{fila[1]} {fila[2]}"
        if not messagebox.askyesno(
                "✅  Confirmar Reactivación",
                f"¿Reactivar a:\n\n{nombre}  ({fila[3]})\n\n"
                "Podrá volver a iniciar sesión."):
            return
        try:
            query("UPDATE empleado SET activo=1, fecha_baja=NULL "
                  "WHERE id_empleado=%s", (id_emp,))
            messagebox.showinfo("✔  Empleado reactivado",
                f"{nombre} fue reactivado.")
            self._cargar()
        except Error as e:
            self.mostrar_error(e)

    # ── Reset de contraseña ───────────────────────────────────
    def _reset_pass(self):
        fila = self._seleccion()
        if not fila: return
        id_emp = fila[0]
        nombre = f"{fila[1]} {fila[2]}"

        dlg = FormDialog(self,
            f"🔑  Resetear Contraseña — {nombre}", [
            ("Nueva contraseña *",    "nueva"),
            ("Confirmar contraseña *","confirmar"),
        ])
        d = dlg.get()
        if not d: return
        if not d["nueva"]:
            messagebox.showerror("Error", "La contraseña no puede estar vacía.")
            return
        if d["nueva"] != d["confirmar"]:
            messagebox.showerror("Error",
                "Las contraseñas no coinciden.")
            return
        if len(d["nueva"]) < 6:
            messagebox.showerror("Error",
                "La contraseña debe tener al menos 6 caracteres.")
            return
        try:
            query("UPDATE empleado SET contrasena=%s "
                  "WHERE id_empleado=%s",
                  (sha256(d["nueva"]), id_emp))
            messagebox.showinfo("✔  Contraseña actualizada",
                f"La contraseña de {nombre} fue cambiada.\n"
                "Comunícale la nueva contraseña en privado.")
        except Error as e:
            self.mostrar_error(e)


# ════════════════════════════════════════════════════════════
#  PANEL PROVEEDORES
# ════════════════════════════════════════════════════════════

class ProveedoresPanel(CRUDPanel):
    TITLE    = "Proveedores"
    ICON     = "🚚"
    SUBTITLE = "Directorio de proveedores"
    COLS     = ["id", "nombre", "contacto", "teléfono", "email", "activo"]
    SQL_LIST = (
        "SELECT id_proveedor, nombre, contacto, telefono, email, "
        "IF(activo,'Sí','No') FROM proveedor ORDER BY nombre"
    )
    SQL_INACT = "UPDATE proveedor SET activo=0 WHERE id_proveedor=%s"

    def form_crear(self):
        dlg = FormDialog(self, "Nuevo Proveedor", [
            ("Nombre",    "nombre"),
            ("Contacto",  "contacto"),
            ("Teléfono",  "telefono"),
            ("Email",     "email"),
        ])
        d = dlg.get()
        if not d: return None
        try:
            query(
                "INSERT INTO proveedor (nombre, contacto, telefono, email) "
                "VALUES (%s,%s,%s,%s)",
                (d["nombre"], d["contacto"], d["telefono"], d["email"]))
            self.notificar("Proveedor creado.")
            return d
        except Error as e:
            self.mostrar_error(e)

    def form_editar(self, fila):
        dlg = FormDialog(self, "Editar Proveedor", [
            ("Nombre",   "nombre"),
            ("Contacto", "contacto"),
            ("Teléfono", "telefono"),
            ("Email",    "email"),
        ])
        self.wait_window(dlg)
        d = dlg.result
        if not d: return None
        try:
            query(
                "UPDATE proveedor SET nombre=%s, contacto=%s, "
                "telefono=%s, email=%s WHERE id_proveedor=%s",
                (d["nombre"], d["contacto"],
                 d["telefono"], d["email"], fila[0]))
            self.notificar("Proveedor actualizado.")
            return d
        except Error as e:
            self.mostrar_error(e)


# ════════════════════════════════════════════════════════════
#  PANEL VENTAS
# ════════════════════════════════════════════════════════════

class VentasPanel(BasePanel):
    """
    Módulo de ingresos con 3 pestañas:
      🛒 Ventas de productos
      📄 Servicios  (copias, impresiones, escaneos…)
      📱 Recargas telefónicas
    """
    def __init__(self, master):
        super().__init__(master)
        self._build()

    # ── Construcción principal ────────────────────────────────
    def _build(self):
        self._page_title(self, "🛒", "Ventas e Ingresos",
                         "Productos · Servicios · Recargas telefónicas")

        # TabView con las 3 pestañas
        self.tabs = ctk.CTkTabview(
            self,
            fg_color=MINT,
            segmented_button_fg_color=SIDE_BG,
            segmented_button_selected_color=TEAL,
            segmented_button_selected_hover_color=TEAL_DARK,
            segmented_button_unselected_color=SIDE_BG,
            segmented_button_unselected_hover_color="#1A5C58",
            text_color=TEXT_LIGHT,
            text_color_disabled=TEXT_MUTED,
        )
        self.tabs.pack(fill="both", expand=True, padx=16, pady=(0, 12))

        self.tabs.add("🛒  Ventas")
        self.tabs.add("📄  Servicios")
        self.tabs.add("📱  Recargas")

        self._build_ventas(self.tabs.tab("🛒  Ventas"))
        self._build_servicios(self.tabs.tab("📄  Servicios"))
        self._build_recargas(self.tabs.tab("📱  Recargas"))

    # ══════════════════════════════════════════════════════════
    # PESTAÑA 1 — VENTAS DE PRODUCTOS
    # ══════════════════════════════════════════════════════════
    def _build_ventas(self, tab):
        # Barra de botones
        bar = ctk.CTkFrame(tab, fg_color="transparent")
        bar.pack(fill="x", pady=(8, 4))
        ctk.CTkButton(bar, text="＋  Nueva Venta",
                      fg_color=GREEN_OK, hover_color="#047857",
                      font=FONT_SM, command=self._nueva_venta
                      ).pack(side="left", padx=4)
        if Sesion.puede("cancelar"):
            ctk.CTkButton(bar, text="✘  Cancelar venta",
                          fg_color=RED_ERR, hover_color="#B91C1C",
                          font=FONT_SM, command=self._cancelar_venta
                          ).pack(side="left", padx=4)
        ctk.CTkButton(bar, text="↻", width=38,
                      fg_color=TEAL_LIGHT, hover_color=TEAL_MID,
                      text_color=TEAL_DARK,
                      command=self._cargar_ventas).pack(side="left", padx=4)

        paned = ctk.CTkFrame(tab, fg_color="transparent")
        paned.pack(fill="both", expand=True, pady=(0, 8))
        paned.grid_columnconfigure(0, weight=2)
        paned.grid_columnconfigure(1, weight=3)
        paned.grid_rowconfigure(0, weight=1)

        left = Card(paned, title="Historial de ventas", icon="📋")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self.tbl_ventas = StyledTable(left,
            ["id", "folio", "fecha", "estado", "método", "cliente",
             "empleado", "total"])
        self.tbl_ventas.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.tbl_ventas.tv.bind("<<TreeviewSelect>>", self._ver_detalle)

        right = Card(paned, title="Detalle de la venta seleccionada", icon="🔍")
        right.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        self.tbl_det = StyledTable(right,
            ["código", "producto", "cantidad", "precio_unit", "subtotal"])
        self.tbl_det.pack(fill="both", expand=True, padx=8, pady=(0, 4))
        self.lbl_totales = ctk.CTkLabel(right, text="",
                                         font=("Trebuchet MS", 12, "bold"),
                                         text_color=TEAL_DARK)
        self.lbl_totales.pack(pady=(0, 8))
        self._cargar_ventas()

    def _cargar_ventas(self):
        try:
            rows, _ = query(
                "SELECT v.id_venta, v.folio, DATE(v.fecha_venta), "
                "v.estado, v.metodo_pago, "
                "CONCAT(IFNULL(c.nombre,'—'),' ',IFNULL(c.apellidos,'')), "
                "CONCAT(e.nombre,' ',e.apellidos), v.total "
                "FROM venta v "
                "LEFT JOIN cliente  c ON c.id_cliente  = v.id_cliente "
                "JOIN      empleado e ON e.id_empleado = v.id_empleado "
                "ORDER BY v.fecha_venta DESC LIMIT 100", fetch=True)
            self.tbl_ventas.cargar(rows)
        except Error as e:
            self.mostrar_error(e)

    def _ver_detalle(self, _=None):
        fila = self.tbl_ventas.seleccionado()
        if not fila: return
        try:
            rows, _ = query(
                "SELECT p.codigo, p.nombre, dv.cantidad, "
                "dv.precio_unitario, dv.subtotal "
                "FROM detalle_venta dv "
                "JOIN producto p ON p.id_producto = dv.id_producto "
                "WHERE dv.id_venta=%s", (fila[0],), fetch=True)
            self.tbl_det.cargar(rows)
            rv, _ = query(
                "SELECT subtotal, descuento, total FROM venta "
                "WHERE id_venta=%s", (fila[0],), fetch=True)
            if rv:
                s, d, t = [float(x) for x in rv[0]]
                self.lbl_totales.configure(
                    text=f"Subtotal: ${s:.2f}  |  "
                         f"Descuento: ${d:.2f}  |  "
                         f"TOTAL: ${t:.2f}")
        except Error as e:
            self.mostrar_error(e)

    def _nueva_venta(self):
        NuevaVentaDialog(self).wait_window()
        self._cargar_ventas()

    def _cancelar_venta(self):
        fila = self.tbl_ventas.seleccionado()
        if not fila:
            messagebox.showwarning("Sin selección",
                                   "Selecciona una venta primero."); return
        if fila[3] == "cancelada":
            messagebox.showinfo("Info", "Esta venta ya está cancelada."); return
        if messagebox.askyesno("Confirmar",
                               f"¿Cancelar la venta {fila[1]}?\n"
                               "El stock será restaurado automáticamente."):
            try:
                query("UPDATE venta SET estado='cancelada' "
                      "WHERE id_venta=%s", (fila[0],))
                self.notificar("Venta cancelada. Stock repuesto.")
                self._cargar_ventas()
            except Error as e:
                self.mostrar_error(e)

    # ══════════════════════════════════════════════════════════
    # PESTAÑA 2 — SERVICIOS (copias, impresiones, escaneos…)
    # ══════════════════════════════════════════════════════════
    def _build_servicios(self, tab):
        # ── Formulario de registro ────────────────────────────
        form = Card(tab, title="Registrar servicio prestado", icon="📄")
        form.pack(fill="x", pady=(8, 6))

        r1 = ctk.CTkFrame(form, fg_color="transparent")
        r1.pack(fill="x", padx=14, pady=(8, 4))

        # Tipo de servicio
        try:
            servs, _ = query(
                "SELECT id_servicio, nombre, precio, unidad "
                "FROM servicio WHERE activo=1 ORDER BY nombre",
                fetch=True)
        except Error:
            servs = []
        self._serv_map = {
            f"{r[1]}  (${float(r[2]):.2f} / {r[3]})": (r[0], float(r[2]))
            for r in servs
        }

        ctk.CTkLabel(r1, text="Servicio:", width=90, font=FONT_SM,
                     text_color=TEXT_MED).pack(side="left")
        self._serv_var = ctk.StringVar(
            value=list(self._serv_map.keys())[0] if self._serv_map else "")
        self._serv_opt = ctk.CTkOptionMenu(
            r1, variable=self._serv_var,
            values=list(self._serv_map.keys()), width=280,
            fg_color=TEAL_LIGHT, button_color=TEAL,
            button_hover_color=TEAL_DARK, text_color=TEXT_DARK,
            command=self._on_serv_select)
        self._serv_opt.pack(side="left", padx=6)

        ctk.CTkLabel(r1, text="Cantidad:", font=FONT_SM,
                     text_color=TEXT_MED).pack(side="left", padx=(14, 4))
        self._serv_cant = ctk.CTkEntry(r1, width=70,
                                        fg_color=TEAL_LIGHT,
                                        border_color=TEAL_MID,
                                        text_color=TEXT_DARK)
        self._serv_cant.insert(0, "1")
        self._serv_cant.pack(side="left")
        self._serv_cant.bind("<KeyRelease>", lambda _: self._actualizar_total_serv())

        ctk.CTkLabel(r1, text="Precio unit.:", font=FONT_SM,
                     text_color=TEXT_MED).pack(side="left", padx=(14, 4))
        self._serv_precio = ctk.CTkEntry(r1, width=80,
                                          fg_color=TEAL_LIGHT,
                                          border_color=TEAL_MID,
                                          text_color=TEXT_DARK)
        self._serv_precio.pack(side="left")
        self._serv_precio.bind("<KeyRelease>", lambda _: self._actualizar_total_serv())
        # Pre-cargar precio del primer servicio
        if self._serv_map:
            primer = list(self._serv_map.values())[0]
            self._serv_precio.insert(0, f"{primer[1]:.2f}")

        r2 = ctk.CTkFrame(form, fg_color="transparent")
        r2.pack(fill="x", padx=14, pady=(0, 8))

        ctk.CTkLabel(r2, text="Descripción:", width=90, font=FONT_SM,
                     text_color=TEXT_MED).pack(side="left")
        self._serv_desc = ctk.CTkEntry(r2, width=260, placeholder_text="Ej: Copia de credencial",
                                        fg_color=TEAL_LIGHT, border_color=TEAL_MID,
                                        text_color=TEXT_DARK)
        self._serv_desc.pack(side="left", padx=6)

        self._serv_total_lbl = ctk.CTkLabel(r2,
            text="Total: $0.00",
            font=("Georgia", 14, "bold"), text_color=GREEN_OK)
        self._serv_total_lbl.pack(side="left", padx=20)

        ctk.CTkButton(r2, text="✔  Registrar servicio",
                      fg_color=GREEN_OK, hover_color="#047857",
                      font=FONT_SM, command=self._guardar_servicio
                      ).pack(side="right", padx=8)

        self._actualizar_total_serv()

        # ── Historial ─────────────────────────────────────────
        hist = Card(tab, title="Historial de servicios", icon="📋")
        hist.pack(fill="both", expand=True, pady=(0, 8))

        bar = ctk.CTkFrame(hist, fg_color="transparent")
        bar.pack(fill="x", padx=10, pady=(6, 0))
        ctk.CTkButton(bar, text="↻  Actualizar", width=120,
                      fg_color=TEAL_LIGHT, hover_color=TEAL_MID,
                      text_color=TEAL_DARK, font=FONT_SM,
                      command=self._cargar_servicios).pack(side="left")
        if Sesion.puede("cancelar"):
            ctk.CTkButton(bar, text="✘  Cancelar servicio",
                          fg_color=RED_ERR, hover_color="#B91C1C",
                          font=FONT_SM, command=self._cancelar_servicio
                          ).pack(side="left", padx=6)

        self.tbl_serv = StyledTable(hist,
            ["id", "folio", "servicio", "descripción",
             "cantidad", "precio_unit", "total", "empleado", "fecha", "estado"])
        self.tbl_serv.pack(fill="both", expand=True, padx=8, pady=(4, 8))
        self._cargar_servicios()

    def _on_serv_select(self, val):
        info = self._serv_map.get(val)
        if info:
            self._serv_precio.delete(0, "end")
            self._serv_precio.insert(0, f"{info[1]:.2f}")
            self._actualizar_total_serv()

    def _actualizar_total_serv(self):
        try:
            cant   = float(self._serv_cant.get())
            precio = float(self._serv_precio.get())
            total  = cant * precio
            self._serv_total_lbl.configure(text=f"Total: ${total:.2f}")
        except (ValueError, AttributeError):
            self._serv_total_lbl.configure(text="Total: $0.00")

    def _guardar_servicio(self):
        key = self._serv_var.get()
        if key not in self._serv_map:
            messagebox.showwarning("Aviso", "Selecciona un servicio."); return
        id_serv, _ = self._serv_map[key]
        try:
            cant   = float(self._serv_cant.get())
            precio = float(self._serv_precio.get())
            assert cant > 0 and precio >= 0
        except (ValueError, AssertionError):
            messagebox.showerror("Error", "Cantidad o precio inválido."); return

        total = round(cant * precio, 2)
        desc  = self._serv_desc.get().strip() or None

        # Generar folio
        try:
            ult, _ = query(
                "SELECT folio FROM servicio_prestado "
                "ORDER BY id_servicio_p DESC LIMIT 1", fetch=True)
            num = int(ult[0][0].split("-")[1]) + 1 if ult else 1
        except Exception:
            num = 1
        folio = f"SRV-{num:05d}"

        try:
            query(
                "INSERT INTO servicio_prestado "
                "(folio, id_servicio, id_empleado, cantidad, "
                "precio_unit, total, descripcion) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (folio, id_serv, Sesion.id_empleado,
                 cant, precio, total, desc))
            messagebox.showinfo("✔  Servicio registrado",
                                f"Folio: {folio}\nTotal: ${total:.2f}")
            self._serv_cant.delete(0, "end")
            self._serv_cant.insert(0, "1")
            self._serv_desc.delete(0, "end")
            self._actualizar_total_serv()
            self._cargar_servicios()
        except Error as e:
            self.mostrar_error(e)

    def _cargar_servicios(self):
        try:
            rows, _ = query(
                "SELECT sp.id_servicio_p, sp.folio, s.nombre, "
                "IFNULL(sp.descripcion,'—'), sp.cantidad, "
                "sp.precio_unit, sp.total, "
                "CONCAT(e.nombre,' ',e.apellidos), "
                "DATE_FORMAT(sp.fecha,'%d/%m/%y %H:%i'), sp.estado "
                "FROM servicio_prestado sp "
                "JOIN servicio  s ON s.id_servicio  = sp.id_servicio "
                "JOIN empleado  e ON e.id_empleado  = sp.id_empleado "
                "ORDER BY sp.fecha DESC LIMIT 100", fetch=True)
            self.tbl_serv.cargar(rows)
        except Error as e:
            self.mostrar_error(e)

    def _cancelar_servicio(self):
        fila = self.tbl_serv.seleccionado()
        if not fila:
            messagebox.showwarning("Sin selección",
                                   "Selecciona un servicio primero."); return
        if str(fila[9]) == "cancelado":
            messagebox.showinfo("Info", "Este servicio ya está cancelado."); return
        if messagebox.askyesno("Confirmar",
                               f"¿Cancelar el servicio {fila[1]}?"):
            try:
                query("UPDATE servicio_prestado SET estado='cancelado' "
                      "WHERE id_servicio_p=%s", (fila[0],))
                self.notificar("Servicio cancelado.")
                self._cargar_servicios()
            except Error as e:
                self.mostrar_error(e)

    # ══════════════════════════════════════════════════════════
    # PESTAÑA 3 — RECARGAS TELEFÓNICAS
    # ══════════════════════════════════════════════════════════
    def _build_recargas(self, tab):
        # ── Formulario ────────────────────────────────────────
        form = Card(tab, title="Registrar recarga telefónica", icon="📱")
        form.pack(fill="x", pady=(8, 6))

        # Cargar compañías y sus montos
        try:
            comps, _ = query(
                "SELECT id_compania, nombre, comision_pct "
                "FROM compania_telefonica WHERE activa=1 ORDER BY nombre",
                fetch=True)
        except Error:
            comps = []
        # { nombre : (id, pct) }
        self._comp_map = {r[1]: (r[0], float(r[2])) for r in comps}

        r1 = ctk.CTkFrame(form, fg_color="transparent")
        r1.pack(fill="x", padx=14, pady=(8, 0))

        # Compañía
        ctk.CTkLabel(r1, text="Compañía:", width=90, font=FONT_SM,
                     text_color=TEXT_MED).pack(side="left")
        self._comp_var = ctk.StringVar(
            value=list(self._comp_map.keys())[0] if self._comp_map else "")
        self._comp_opt = ctk.CTkOptionMenu(
            r1, variable=self._comp_var,
            values=list(self._comp_map.keys()), width=160,
            fg_color=TEAL_LIGHT, button_color=TEAL,
            button_hover_color=TEAL_DARK, text_color=TEXT_DARK,
            command=self._on_comp_select)
        self._comp_opt.pack(side="left", padx=6)

        # Monto (se rellena al elegir compañía)
        ctk.CTkLabel(r1, text="Monto $:", font=FONT_SM,
                     text_color=TEXT_MED).pack(side="left", padx=(14, 4))
        self._rec_monto_var = ctk.StringVar()
        self._rec_monto_opt = ctk.CTkOptionMenu(
            r1, variable=self._rec_monto_var,
            values=["—"], width=110,
            fg_color=TEAL_LIGHT, button_color=TEAL,
            button_hover_color=TEAL_DARK, text_color=TEXT_DARK,
            command=lambda _: self._actualizar_comision())
        self._rec_monto_opt.pack(side="left", padx=6)

        # Comisión estimada (solo lectura)
        self._rec_com_lbl = ctk.CTkLabel(r1,
            text="Comisión: $0.00",
            font=("Trebuchet MS", 11, "bold"), text_color=ACCENT)
        self._rec_com_lbl.pack(side="left", padx=20)

        r2 = ctk.CTkFrame(form, fg_color="transparent")
        r2.pack(fill="x", padx=14, pady=(6, 8))

        # Número telefónico
        ctk.CTkLabel(r2, text="Número (10 dígitos):", width=150,
                     font=FONT_SM, text_color=TEXT_MED).pack(side="left")
        self._rec_tel = ctk.CTkEntry(r2, width=140,
                                      placeholder_text="5551234567",
                                      fg_color=TEAL_LIGHT,
                                      border_color=TEAL_MID,
                                      text_color=TEXT_DARK)
        self._rec_tel.pack(side="left", padx=6)

        # Método de pago
        ctk.CTkLabel(r2, text="Cobro:", font=FONT_SM,
                     text_color=TEXT_MED).pack(side="left", padx=(14, 4))
        self._rec_pago = ctk.StringVar(value="efectivo")
        ctk.CTkOptionMenu(r2, variable=self._rec_pago,
                          values=["efectivo", "tarjeta", "transferencia"],
                          width=130,
                          fg_color=TEAL_LIGHT, button_color=TEAL,
                          button_hover_color=TEAL_DARK,
                          text_color=TEXT_DARK).pack(side="left", padx=6)

        ctk.CTkButton(r2, text="📱  Registrar recarga",
                      fg_color=TEAL, hover_color=TEAL_DARK,
                      font=FONT_SM, command=self._guardar_recarga
                      ).pack(side="right", padx=8)

        # Inicializar montos con la primera compañía
        if self._comp_map:
            self._on_comp_select(list(self._comp_map.keys())[0])

        # ── Resumen del día ───────────────────────────────────
        self._rec_resumen_lbl = ctk.CTkLabel(form, text="",
            font=FONT_XS, text_color=TEXT_MUTED)
        self._rec_resumen_lbl.pack(pady=(0, 6))

        # ── Historial ─────────────────────────────────────────
        hist = Card(tab, title="Historial de recargas", icon="📋")
        hist.pack(fill="both", expand=True, pady=(0, 8))

        bar = ctk.CTkFrame(hist, fg_color="transparent")
        bar.pack(fill="x", padx=10, pady=(6, 0))
        ctk.CTkButton(bar, text="↻  Actualizar", width=120,
                      fg_color=TEAL_LIGHT, hover_color=TEAL_MID,
                      text_color=TEAL_DARK, font=FONT_SM,
                      command=self._cargar_recargas).pack(side="left")

        self.tbl_rec = StyledTable(hist,
            ["id", "folio", "compañía", "número",
             "monto", "comisión", "empleado", "fecha", "estado"])
        self.tbl_rec.pack(fill="both", expand=True, padx=8, pady=(4, 8))
        self._cargar_recargas()

    def _on_comp_select(self, nombre):
        """Cuando el usuario elige compañía, carga sus montos disponibles."""
        if nombre not in self._comp_map: return
        id_c, _ = self._comp_map[nombre]
        try:
            montos, _ = query(
                "SELECT monto FROM recarga_monto "
                "WHERE id_compania=%s AND activo=1 ORDER BY monto",
                (id_c,), fetch=True)
            vals = [f"{float(m[0]):.0f}" for m in montos] if montos else ["50"]
        except Error:
            vals = ["10", "20", "30", "50", "100", "200"]
        self._rec_monto_opt.configure(values=vals)
        self._rec_monto_var.set(vals[0])
        self._actualizar_comision()

    def _actualizar_comision(self):
        nombre = self._comp_var.get()
        if nombre not in self._comp_map: return
        _, pct = self._comp_map[nombre]
        try:
            monto = float(self._rec_monto_var.get())
            com   = round(monto * pct / 100, 2)
            self._rec_com_lbl.configure(
                text=f"Comisión: ${com:.2f}  ({pct:.1f}%)")
        except ValueError:
            self._rec_com_lbl.configure(text="Comisión: $0.00")

    def _guardar_recarga(self):
        nombre_comp = self._comp_var.get()
        if nombre_comp not in self._comp_map:
            messagebox.showwarning("Aviso", "Selecciona una compañía."); return

        tel = self._rec_tel.get().strip()
        if len(tel) != 10 or not tel.isdigit():
            messagebox.showerror("Número inválido",
                "El número debe tener exactamente 10 dígitos numéricos."); return

        try:
            monto = float(self._rec_monto_var.get())
            assert monto > 0
        except (ValueError, AssertionError):
            messagebox.showerror("Error", "Monto inválido."); return

        id_c, pct = self._comp_map[nombre_comp]
        comision   = round(monto * pct / 100, 2)

        # Generar folio
        try:
            ult, _ = query(
                "SELECT folio FROM recarga "
                "ORDER BY id_recarga DESC LIMIT 1", fetch=True)
            num = int(ult[0][0].split("-")[1]) + 1 if ult else 1
        except Exception:
            num = 1
        folio = f"REC-{num:05d}"

        try:
            query(
                "INSERT INTO recarga "
                "(folio, id_compania, id_empleado, numero_tel, "
                "monto, comision, estado) "
                "VALUES (%s,%s,%s,%s,%s,%s,'exitosa')",
                (folio, id_c, Sesion.id_empleado, tel, monto, comision))
            messagebox.showinfo(
                "✔  Recarga registrada",
                f"Folio:     {folio}\n"
                f"Compañía:  {nombre_comp}\n"
                f"Número:    {tel}\n"
                f"Monto:     ${monto:.2f}\n"
                f"Comisión ganada: ${comision:.2f}")
            self._rec_tel.delete(0, "end")
            self._cargar_recargas()
            self._actualizar_resumen()
        except Error as e:
            self.mostrar_error(e)

    def _cargar_recargas(self):
        try:
            rows, _ = query(
                "SELECT r.id_recarga, r.folio, ct.nombre, r.numero_tel, "
                "r.monto, r.comision, "
                "CONCAT(e.nombre,' ',e.apellidos), "
                "DATE_FORMAT(r.fecha,'%d/%m/%y %H:%i'), r.estado "
                "FROM recarga r "
                "JOIN compania_telefonica ct "
                "  ON ct.id_compania = r.id_compania "
                "JOIN empleado e ON e.id_empleado = r.id_empleado "
                "ORDER BY r.fecha DESC LIMIT 100", fetch=True)
            self.tbl_rec.cargar(rows)
            self._actualizar_resumen()
        except Error as e:
            self.mostrar_error(e)

    def _actualizar_resumen(self):
        """Muestra totales del día en la etiqueta debajo del formulario."""
        try:
            r, _ = query(
                "SELECT COUNT(*), IFNULL(SUM(monto),0), "
                "IFNULL(SUM(comision),0) "
                "FROM recarga "
                "WHERE DATE(fecha)=CURDATE() AND estado='exitosa'",
                fetch=True)
            if r:
                cnt, total_m, total_c = r[0]
                self._rec_resumen_lbl.configure(
                    text=f"Hoy: {cnt} recarga(s) — "
                         f"Monto total: ${float(total_m):.2f} — "
                         f"Comisiones ganadas: ${float(total_c):.2f}")
        except Error:
            pass


class NuevaVentaDialog(ctk.CTkToplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Nueva Venta")
        self.geometry("720x600")
        self.configure(fg_color=MINT)
        self.grab_set()
        self._items = []
        self._build()

    def _build(self):
        # Header
        hdr = ctk.CTkFrame(self, fg_color=TEAL, height=56, corner_radius=0)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        ctk.CTkLabel(hdr, text="🛒  Registrar Nueva Venta",
                     font=FONT_H2, text_color=WHITE).pack(
                         side="left", padx=20, pady=14)

        # Empleado y cliente
        top = ctk.CTkFrame(self, fg_color=WHITE, corner_radius=10,
                            border_width=1, border_color=BORDER)
        top.pack(fill="x", padx=20, pady=10)

        r1 = ctk.CTkFrame(top, fg_color="transparent")
        r1.pack(fill="x", padx=14, pady=8)

        emps, _ = query(
            "SELECT id_empleado, CONCAT(nombre,' ',apellidos) "
            "FROM empleado WHERE activo=1", fetch=True)
        self._emp_map = {r[1]: r[0] for r in emps}
        ctk.CTkLabel(r1, text="Empleado:", width=90, font=FONT_SM,
                     text_color=TEXT_MED).pack(side="left")
        self._emp_var = ctk.StringVar(
            value=list(self._emp_map.keys())[0] if self._emp_map else "")
        ctk.CTkOptionMenu(r1, variable=self._emp_var,
                          values=list(self._emp_map.keys()), width=200,
                          fg_color=TEAL_LIGHT, button_color=TEAL,
                          button_hover_color=TEAL_DARK,
                          text_color=TEXT_DARK).pack(side="left", padx=6)

        clis, _ = query(
            "SELECT id_cliente, CONCAT(nombre,' ',IFNULL(apellidos,'')) "
            "FROM cliente WHERE activo=1", fetch=True)
        self._cli_map = {"— Sin cliente —": None}
        self._cli_map.update({r[1]: r[0] for r in clis})
        ctk.CTkLabel(r1, text="Cliente:", width=80, font=FONT_SM,
                     text_color=TEXT_MED).pack(side="left", padx=(20, 0))
        self._cli_var = ctk.StringVar(value="— Sin cliente —")
        ctk.CTkOptionMenu(r1, variable=self._cli_var,
                          values=list(self._cli_map.keys()), width=200,
                          fg_color=TEAL_LIGHT, button_color=TEAL,
                          button_hover_color=TEAL_DARK,
                          text_color=TEXT_DARK).pack(side="left", padx=6)

        r2 = ctk.CTkFrame(top, fg_color="transparent")
        r2.pack(fill="x", padx=14, pady=(0, 8))
        ctk.CTkLabel(r2, text="Método de pago:", width=120, font=FONT_SM,
                     text_color=TEXT_MED).pack(side="left")
        self._metodo_var = ctk.StringVar(value="efectivo")
        ctk.CTkOptionMenu(r2, variable=self._metodo_var,
                          values=["efectivo", "tarjeta", "transferencia"],
                          width=160,
                          fg_color=TEAL_LIGHT, button_color=TEAL,
                          button_hover_color=TEAL_DARK,
                          text_color=TEXT_DARK).pack(side="left", padx=6)

        # Agregar producto
        mid = ctk.CTkFrame(self, fg_color=WHITE, corner_radius=10,
                            border_width=1, border_color=BORDER)
        mid.pack(fill="x", padx=20, pady=4)
        r3 = ctk.CTkFrame(mid, fg_color="transparent")
        r3.pack(fill="x", padx=14, pady=8)

        prods, _ = query(
            "SELECT id_producto, CONCAT(codigo,' — ',nombre), "
            "precio_venta, stock_actual "
            "FROM producto WHERE activo=1 AND stock_actual>0",
            fetch=True)
        self._prod_map = {r[1]: (r[0], float(r[2]), int(r[3]))
                          for r in prods}
        ctk.CTkLabel(r3, text="Producto:", width=80, font=FONT_SM,
                     text_color=TEXT_MED).pack(side="left")
        self._prod_var = ctk.StringVar(
            value=list(self._prod_map.keys())[0] if self._prod_map else "")
        ctk.CTkOptionMenu(r3, variable=self._prod_var,
                          values=list(self._prod_map.keys()), width=270,
                          fg_color=TEAL_LIGHT, button_color=TEAL,
                          button_hover_color=TEAL_DARK,
                          text_color=TEXT_DARK).pack(side="left", padx=6)
        ctk.CTkLabel(r3, text="Cant:", font=FONT_SM,
                     text_color=TEXT_MED).pack(side="left", padx=(10, 4))
        self._cant_e = ctk.CTkEntry(r3, width=60,
                                    fg_color=TEAL_LIGHT,
                                    border_color=TEAL_MID,
                                    text_color=TEXT_DARK)
        self._cant_e.insert(0, "1")
        self._cant_e.pack(side="left")
        ctk.CTkButton(r3, text="➕  Agregar", width=110,
                      fg_color=TEAL, hover_color=TEAL_DARK,
                      font=FONT_SM,
                      command=self._agregar).pack(side="left", padx=8)

        # Tabla ítems
        card = Card(self)
        card.pack(fill="both", expand=True, padx=20, pady=4)
        self.tbl = StyledTable(card,
            ["producto", "cantidad", "precio", "subtotal"])
        self.tbl.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # Totales
        bot = ctk.CTkFrame(self, fg_color=WHITE, corner_radius=10,
                            border_width=1, border_color=BORDER)
        bot.pack(fill="x", padx=20, pady=8)
        r4 = ctk.CTkFrame(bot, fg_color="transparent")
        r4.pack(fill="x", padx=14, pady=8)
        ctk.CTkLabel(r4, text="Descuento $:", font=FONT_SM,
                     text_color=TEXT_MED).pack(side="left")
        self._desc_e = ctk.CTkEntry(r4, width=80,
                                    fg_color=TEAL_LIGHT,
                                    border_color=TEAL_MID,
                                    text_color=TEXT_DARK)
        self._desc_e.insert(0, "0")
        self._desc_e.pack(side="left", padx=6)
        self.lbl_total = ctk.CTkLabel(
            r4, text="TOTAL: $0.00",
            font=("Georgia", 16, "bold"), text_color=GREEN_OK)
        self.lbl_total.pack(side="right", padx=10)
        ctk.CTkButton(bot, text="✔  Confirmar Venta",
                      fg_color=GREEN_OK, hover_color="#047857",
                      height=40, font=FONT_B,
                      command=self._guardar).pack(pady=(0, 10))

    def _agregar(self):
        key = self._prod_var.get()
        if key not in self._prod_map: return
        id_p, precio, stock = self._prod_map[key]
        try:
            cant = int(self._cant_e.get())
        except ValueError:
            messagebox.showerror("Error", "Cantidad inválida.")
            return
        if cant <= 0 or cant > stock:
            messagebox.showerror("Error",
                                 f"Cantidad inválida (stock disponible: {stock}).")
            return
        self._items.append({"nombre": key, "id": id_p,
                             "precio": precio, "cantidad": cant,
                             "subtotal": precio * cant})
        self._refrescar()

    def _refrescar(self):
        self.tbl.cargar(
            [(i["nombre"], i["cantidad"],
              f"${i['precio']:.2f}", f"${i['subtotal']:.2f}")
             for i in self._items])
        sub = sum(i["subtotal"] for i in self._items)
        try:
            desc = float(self._desc_e.get())
        except Exception:
            desc = 0
        total = sub - desc
        self.lbl_total.configure(text=f"TOTAL: ${total:,.2f}")

    def _guardar(self):
        if not self._items:
            messagebox.showwarning("Vacío",
                                   "Agrega al menos un producto.")
            return
        id_emp = self._emp_map.get(self._emp_var.get())
        id_cli = self._cli_map.get(self._cli_var.get())
        metodo = self._metodo_var.get()
        try:
            desc = float(self._desc_e.get())
        except Exception:
            desc = 0.0

        rows, _ = query(
            "SELECT folio FROM venta ORDER BY id_venta DESC LIMIT 1",
            fetch=True)
        num = int(rows[0][0].split("-")[1]) + 1 if rows else 1
        folio = f"VTA-{num:05d}"

        sub   = sum(i["subtotal"] for i in self._items)
        total = sub - desc

        try:
            id_v = query(
                "INSERT INTO venta "
                "(folio, id_cliente, id_empleado, metodo_pago, "
                "subtotal, descuento, total, estado) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,'pagada')",
                (folio, id_cli, id_emp, metodo, sub, desc, total))
            for it in self._items:
                query(
                    "INSERT INTO detalle_venta "
                    "(id_venta, id_producto, cantidad, "
                    "precio_unitario, subtotal) "
                    "VALUES (%s,%s,%s,%s,%s)",
                    (id_v, it["id"], it["cantidad"],
                     it["precio"], it["subtotal"]))
            messagebox.showinfo("✔  Venta registrada",
                                f"Folio: {folio}\nTotal: ${total:,.2f}")
            self.destroy()
        except Error as e:
            messagebox.showerror("Error de BD", str(e))


# ════════════════════════════════════════════════════════════
#  PANEL COMPRAS
# ════════════════════════════════════════════════════════════

class ComprasPanel(BasePanel):
    def __init__(self, master):
        super().__init__(master)
        self._build()

    def _build(self):
        hdr = self._page_title(self, "📥", "Órdenes de Compra",
                               "Compras a proveedores y control de stock")
        ctk.CTkButton(hdr, text="＋  Nueva Compra",
                      fg_color=GREEN_OK, hover_color="#047857",
                      font=FONT_SM,
                      command=self._nueva).pack(side="right", padx=4)
        ctk.CTkButton(hdr, text="↻", width=38,
                      fg_color=TEAL_LIGHT, hover_color=TEAL_MID,
                      text_color=TEAL_DARK,
                      command=self._cargar).pack(side="right", padx=4)

        paned = ctk.CTkFrame(self, fg_color="transparent")
        paned.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        paned.grid_columnconfigure(0, weight=2)
        paned.grid_columnconfigure(1, weight=3)
        paned.grid_rowconfigure(0, weight=1)

        left = Card(paned, title="Órdenes registradas", icon="📋")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.tbl = StyledTable(left,
            ["id", "folio", "fecha", "estado", "proveedor", "total"])
        self.tbl.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.tbl.tv.bind("<<TreeviewSelect>>", self._ver_det)

        right = Card(paned, title="Detalle de la orden", icon="🔍")
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        self.tbl_det = StyledTable(right,
            ["código", "producto", "cantidad_pedida",
             "cantidad_recibida", "costo", "subtotal"])
        self.tbl_det.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self._cargar()

    def _cargar(self):
        try:
            rows, _ = query(
                "SELECT oc.id_orden, oc.folio, DATE(oc.fecha_orden), "
                "oc.estado, prov.nombre, oc.total "
                "FROM orden_compra oc "
                "JOIN proveedor prov "
                "ON prov.id_proveedor = oc.id_proveedor "
                "ORDER BY oc.fecha_orden DESC LIMIT 100",
                fetch=True)
            self.tbl.cargar(rows)
        except Error as e:
            self.mostrar_error(e)

    def _ver_det(self, _=None):
        fila = self.tbl.seleccionado()
        if not fila: return
        try:
            rows, _ = query(
                "SELECT p.codigo, p.nombre, doc.cantidad_pedida, "
                "doc.cantidad_recibida, doc.costo_unitario, doc.subtotal "
                "FROM detalle_orden_compra doc "
                "JOIN producto p ON p.id_producto = doc.id_producto "
                "WHERE doc.id_orden=%s",
                (fila[0],), fetch=True)
            self.tbl_det.cargar(rows)
        except Error as e:
            self.mostrar_error(e)

    def _nueva(self):
        NuevaCompraDialog(self).wait_window()
        self._cargar()


class NuevaCompraDialog(ctk.CTkToplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Nueva Orden de Compra")
        self.geometry("680x540")
        self.configure(fg_color=MINT)
        self.grab_set()
        self._items = []
        self._build()

    def _build(self):
        hdr = ctk.CTkFrame(self, fg_color=TEAL, height=56, corner_radius=0)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        ctk.CTkLabel(hdr, text="📥  Nueva Orden de Compra",
                     font=FONT_H2, text_color=WHITE).pack(
                         side="left", padx=20, pady=14)

        top = ctk.CTkFrame(self, fg_color=WHITE, corner_radius=10,
                            border_width=1, border_color=BORDER)
        top.pack(fill="x", padx=20, pady=10)
        r = ctk.CTkFrame(top, fg_color="transparent")
        r.pack(fill="x", padx=14, pady=8)

        provs, _ = query(
            "SELECT id_proveedor, nombre FROM proveedor WHERE activo=1",
            fetch=True)
        self._prov_map = {r[1]: r[0] for r in provs}
        ctk.CTkLabel(r, text="Proveedor:", width=90, font=FONT_SM,
                     text_color=TEXT_MED).pack(side="left")
        self._prov_var = ctk.StringVar(
            value=list(self._prov_map.keys())[0] if self._prov_map else "")
        ctk.CTkOptionMenu(r, variable=self._prov_var,
                          values=list(self._prov_map.keys()), width=200,
                          fg_color=TEAL_LIGHT, button_color=TEAL,
                          button_hover_color=TEAL_DARK,
                          text_color=TEXT_DARK).pack(side="left", padx=6)

        emps, _ = query(
            "SELECT id_empleado, CONCAT(nombre,' ',apellidos) "
            "FROM empleado WHERE activo=1", fetch=True)
        self._emp_map = {r[1]: r[0] for r in emps}
        ctk.CTkLabel(r, text="Empleado:", width=80, font=FONT_SM,
                     text_color=TEXT_MED).pack(side="left", padx=(20, 0))
        self._emp_var = ctk.StringVar(
            value=list(self._emp_map.keys())[0] if self._emp_map else "")
        ctk.CTkOptionMenu(r, variable=self._emp_var,
                          values=list(self._emp_map.keys()), width=200,
                          fg_color=TEAL_LIGHT, button_color=TEAL,
                          button_hover_color=TEAL_DARK,
                          text_color=TEXT_DARK).pack(side="left", padx=6)

        mid = ctk.CTkFrame(self, fg_color=WHITE, corner_radius=10,
                            border_width=1, border_color=BORDER)
        mid.pack(fill="x", padx=20, pady=4)
        r2 = ctk.CTkFrame(mid, fg_color="transparent")
        r2.pack(fill="x", padx=14, pady=8)

        prods, _ = query(
            "SELECT id_producto, CONCAT(codigo,' — ',nombre) "
            "FROM producto WHERE activo=1", fetch=True)
        self._prod_map = {r[1]: r[0] for r in prods}
        ctk.CTkLabel(r2, text="Producto:", width=80, font=FONT_SM,
                     text_color=TEXT_MED).pack(side="left")
        self._prod_var = ctk.StringVar(
            value=list(self._prod_map.keys())[0] if self._prod_map else "")
        ctk.CTkOptionMenu(r2, variable=self._prod_var,
                          values=list(self._prod_map.keys()), width=240,
                          fg_color=TEAL_LIGHT, button_color=TEAL,
                          button_hover_color=TEAL_DARK,
                          text_color=TEXT_DARK).pack(side="left", padx=6)
        ctk.CTkLabel(r2, text="Cant:", font=FONT_SM,
                     text_color=TEXT_MED).pack(side="left")
        self._cant_e = ctk.CTkEntry(r2, width=60,
                                    fg_color=TEAL_LIGHT,
                                    border_color=TEAL_MID,
                                    text_color=TEXT_DARK)
        self._cant_e.insert(0, "10")
        self._cant_e.pack(side="left", padx=4)
        ctk.CTkLabel(r2, text="Costo $:", font=FONT_SM,
                     text_color=TEXT_MED).pack(side="left")
        self._costo_e = ctk.CTkEntry(r2, width=80,
                                     fg_color=TEAL_LIGHT,
                                     border_color=TEAL_MID,
                                     text_color=TEXT_DARK)
        self._costo_e.insert(0, "0.00")
        self._costo_e.pack(side="left", padx=4)
        ctk.CTkButton(r2, text="➕", width=60,
                      fg_color=TEAL, hover_color=TEAL_DARK,
                      command=self._agregar).pack(side="left", padx=6)

        card = Card(self)
        card.pack(fill="both", expand=True, padx=20, pady=4)
        self.tbl = StyledTable(card,
            ["producto", "cantidad", "costo", "subtotal"])
        self.tbl.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.lbl_tot = ctk.CTkLabel(self, text="Total: $0.00",
                                     font=("Georgia", 15, "bold"),
                                     text_color=GREEN_OK)
        self.lbl_tot.pack()
        ctk.CTkButton(self, text="✔  Registrar Compra",
                      fg_color=GREEN_OK, hover_color="#047857",
                      height=40, font=FONT_B,
                      command=self._guardar).pack(pady=10)

    def _agregar(self):
        key = self._prod_var.get()
        if key not in self._prod_map: return
        try:
            cant  = int(self._cant_e.get())
            costo = float(self._costo_e.get())
        except ValueError:
            messagebox.showerror("Error", "Valores inválidos.")
            return
        self._items.append({"nombre": key, "id": self._prod_map[key],
                             "cantidad": cant, "costo": costo,
                             "subtotal": cant * costo})
        self.tbl.cargar(
            [(i["nombre"], i["cantidad"],
              f"${i['costo']:.2f}", f"${i['subtotal']:.2f}")
             for i in self._items])
        self.lbl_tot.configure(
            text=f"Total: ${sum(i['subtotal'] for i in self._items):,.2f}")

    def _guardar(self):
        if not self._items:
            messagebox.showwarning("Vacío",
                                   "Agrega al menos un producto.")
            return
        id_prov = self._prov_map[self._prov_var.get()]
        id_emp  = self._emp_map[self._emp_var.get()]

        rows, _ = query(
            "SELECT folio FROM orden_compra "
            "ORDER BY id_orden DESC LIMIT 1",
            fetch=True)
        num = int(rows[0][0].split("-")[1]) + 1 if rows else 1
        folio = f"OC-{num:05d}"
        total = sum(i["subtotal"] for i in self._items)

        try:
            id_oc = query(
                "INSERT INTO orden_compra "
                "(folio, id_proveedor, id_empleado, total, estado) "
                "VALUES (%s,%s,%s,%s,'recibida')",
                (folio, id_prov, id_emp, total))
            for it in self._items:
                query(
                    "INSERT INTO detalle_orden_compra "
                    "(id_orden, id_producto, cantidad_pedida, "
                    "cantidad_recibida, costo_unitario, subtotal) "
                    "VALUES (%s,%s,%s,%s,%s,%s)",
                    (id_oc, it["id"], it["cantidad"],
                     it["cantidad"], it["costo"], it["subtotal"]))
            messagebox.showinfo("✔  Compra registrada",
                                "Compra guardada. Stock actualizado.")
            self.destroy()
        except Error as e:
            messagebox.showerror("Error de BD", str(e))


# ════════════════════════════════════════════════════════════
#  PANEL MI PERFIL — Cualquier empleado puede cambiar su pass
# ════════════════════════════════════════════════════════════

class MiPerfilPanel(BasePanel):
    """
    Cada empleado puede:
      - Ver sus propios datos
      - Cambiar SU PROPIA contraseña (verificando la actual)
    """
    COLOR_PUESTO = {
        "Dueño":     "#7C3AED",
        "Encargado": TEAL,
        "Cajero":    GREEN_OK,
        "Ayudante":  ACCENT,
    }

    def __init__(self, master):
        super().__init__(master)
        self._build()

    def _build(self):
        self._page_title(self, "👤", "Mi Perfil",
                         "Información de tu cuenta y cambio de contraseña")

        outer = ctk.CTkFrame(self, fg_color="transparent")
        outer.pack(fill="both", expand=True, padx=40, pady=10)
        outer.grid_columnconfigure((0,1), weight=1)
        outer.grid_rowconfigure(0, weight=1)

        # ── Tarjeta de datos ──────────────────────────────────
        info_card = Card(outer, title="Mis datos", icon="📋")
        info_card.grid(row=0, column=0, sticky="nsew", padx=(0,10), pady=4)

        color = self.COLOR_PUESTO.get(Sesion.puesto, TEAL)
        badge_f = ctk.CTkFrame(info_card, fg_color=color,
                               corner_radius=40, height=70, width=70)
        badge_f.pack(pady=(16,6))
        badge_f.pack_propagate(False)
        icono = {"Dueño":"👑","Encargado":"🔑","Cajero":"🧾","Ayudante":"🛠"
                 }.get(Sesion.puesto, "👤")
        ctk.CTkLabel(badge_f, text=icono,
                     font=("Segoe UI Emoji", 30)).pack(expand=True)

        ctk.CTkLabel(info_card, text=Sesion.nombre,
                     font=FONT_H1, text_color=TEXT_DARK).pack(pady=(4,0))

        pill_f = ctk.CTkFrame(info_card, fg_color=color,
                               corner_radius=20, height=26)
        pill_f.pack(pady=4)
        ctk.CTkLabel(pill_f,
            text=f"  {Sesion.puesto.upper()}  ",
            font=FONT_XS, text_color=WHITE).pack(padx=8, pady=3)

        # Permisos que tiene
        permisos = sorted(Sesion.ACCIONES_PERMITIDAS.get(Sesion.puesto, set()))
        ctk.CTkLabel(info_card, text="Permisos de tu rol:",
                     font=FONT_SM, text_color=TEXT_MED).pack(pady=(14,4))
        perm_frame = ctk.CTkScrollableFrame(info_card, height=120,
                                             fg_color=TEAL_LIGHT,
                                             corner_radius=8)
        perm_frame.pack(fill="x", padx=16, pady=(0,12))
        for p in permisos:
            ctk.CTkLabel(perm_frame,
                text=f"✔  {p.replace('_',' ').capitalize()}",
                font=FONT_XS, text_color=TEAL_DARK,
                anchor="w").pack(fill="x", padx=8, pady=1)

        # ── Tarjeta cambio de contraseña ──────────────────────
        pass_card = Card(outer, title="Cambiar mi contraseña", icon="🔑")
        pass_card.grid(row=0, column=1, sticky="nsew", padx=(10,0), pady=4)

        ctk.CTkLabel(pass_card,
            text="Solo tú puedes cambiar tu contraseña.\n"
                 "El dueño puede resetearte la contraseña si la olvidas.",
            font=FONT_XS, text_color=TEXT_MUTED,
            justify="center", wraplength=280).pack(pady=(12,10))

        self._entries = {}
        for lbl, key in [
            ("Contraseña actual",      "actual"),
            ("Nueva contraseña",       "nueva"),
            ("Confirmar nueva",        "confirmar"),
        ]:
            row = ctk.CTkFrame(pass_card, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=5)
            ctk.CTkLabel(row, text=lbl, width=160, anchor="w",
                         font=FONT_SM, text_color=TEXT_MED).pack(side="left")
            e = ctk.CTkEntry(row, show="•", width=180,
                             fg_color=TEAL_LIGHT,
                             border_color=TEAL_MID,
                             text_color=TEXT_DARK)
            e.pack(side="left")
            self._entries[key] = e

        self.lbl_estado = ctk.CTkLabel(pass_card, text="",
                                        font=FONT_SM)
        self.lbl_estado.pack(pady=4)

        ctk.CTkButton(pass_card,
            text="🔑  Cambiar contraseña",
            fg_color=TEAL, hover_color=TEAL_DARK,
            height=40, font=FONT_B,
            command=self._cambiar_pass).pack(pady=(0,16))

    def _cambiar_pass(self):
        actual    = self._entries["actual"].get()
        nueva     = self._entries["nueva"].get()
        confirmar = self._entries["confirmar"].get()

        self.lbl_estado.configure(text="", text_color=RED_ERR)

        if not actual or not nueva:
            self.lbl_estado.configure(
                text="⚠  Completa todos los campos.")
            return
        if nueva != confirmar:
            self.lbl_estado.configure(
                text="✖  Las contraseñas nuevas no coinciden.")
            return
        if len(nueva) < 6:
            self.lbl_estado.configure(
                text="✖  Mínimo 6 caracteres.")
            return

        try:
            rows, _ = query(
                "SELECT id_empleado FROM empleado "
                "WHERE id_empleado=%s AND contrasena=%s AND activo=1",
                (Sesion.id_empleado, sha256(actual)), fetch=True)
        except Error as e:
            self.mostrar_error(e); return

        if not rows:
            self.lbl_estado.configure(
                text="✖  La contraseña actual es incorrecta.")
            return

        try:
            query("UPDATE empleado SET contrasena=%s WHERE id_empleado=%s",
                  (sha256(nueva), Sesion.id_empleado))
            for e in self._entries.values():
                e.delete(0, "end")
            self.lbl_estado.configure(
                text="✔  Contraseña actualizada exitosamente.",
                text_color=GREEN_OK)
        except Error as e:
            self.mostrar_error(e)


# ════════════════════════════════════════════════════════════
#  PANEL REPORTES
# ════════════════════════════════════════════════════════════

class ReportesPanel(BasePanel):
    REPORTES = [
        ("⚠  Stock bajo",
         "SELECT p.codigo, p.nombre, p.stock_actual, p.stock_minimo, "
         "(p.stock_minimo - p.stock_actual) AS faltante "
         "FROM producto p WHERE p.activo=1 AND p.stock_actual <= p.stock_minimo "
         "ORDER BY faltante DESC"),

        ("📦  Inventario completo",
         "SELECT p.codigo, p.nombre, c.nombre AS categoria, "
         "p.stock_actual, p.stock_minimo, p.precio_compra, p.precio_venta "
         "FROM producto p JOIN categoria c ON c.id_categoria=p.id_categoria "
         "WHERE p.activo=1 ORDER BY p.nombre"),

        ("💹  Valor del inventario",
         "SELECT c.nombre AS categoria, "
         "SUM(p.stock_actual*p.precio_compra) AS costo_total, "
         "SUM(p.stock_actual*p.precio_venta) AS valor_venta, "
         "SUM(p.stock_actual*(p.precio_venta-p.precio_compra)) AS ganancia_potencial "
         "FROM producto p JOIN categoria c ON c.id_categoria=p.id_categoria "
         "WHERE p.activo=1 GROUP BY c.id_categoria, c.nombre"),

        ("📈  Rentabilidad por producto",
         "SELECT p.codigo, p.nombre, p.precio_compra, p.precio_venta, "
         "ROUND(p.precio_venta-p.precio_compra,2) AS ganancia_unit, "
         "ROUND((p.precio_venta-p.precio_compra)/p.precio_compra*100,1) AS margen_pct "
         "FROM producto p WHERE p.activo=1 ORDER BY margen_pct DESC"),

        ("🏆  Top productos vendidos",
         "SELECT p.codigo, p.nombre, "
         "SUM(dv.cantidad) AS unidades, SUM(dv.subtotal) AS ingresos "
         "FROM detalle_venta dv "
         "JOIN venta v ON v.id_venta=dv.id_venta AND v.estado='pagada' "
         "JOIN producto p ON p.id_producto=dv.id_producto "
         "GROUP BY p.id_producto ORDER BY unidades DESC LIMIT 20"),

        ("👥  Ventas por empleado",
         "SELECT CONCAT(e.nombre,' ',e.apellidos) AS empleado, "
         "COUNT(v.id_venta) AS ventas, SUM(v.total) AS total_vendido "
         "FROM venta v JOIN empleado e ON e.id_empleado=v.id_empleado "
         "WHERE v.estado='pagada' "
         "GROUP BY e.id_empleado ORDER BY total_vendido DESC"),

        ("💳  Ventas por método de pago",
         "SELECT metodo_pago, COUNT(*) AS ventas, SUM(total) AS monto "
         "FROM venta WHERE estado='pagada' GROUP BY metodo_pago"),

        ("📱  Recargas del mes",
         "SELECT comp.nombre AS compania, COUNT(*) AS recargas, "
         "SUM(r.monto) AS monto_total, SUM(r.comision) AS comision "
         "FROM recarga r "
         "JOIN compania_telefonica comp ON comp.id_compania=r.id_compania "
         "WHERE r.estado='exitosa' "
         "AND MONTH(r.fecha)=MONTH(CURDATE()) "
         "GROUP BY comp.id_compania ORDER BY comision DESC"),

        ("🖨  Servicios del mes",
         "SELECT s.nombre, COUNT(sp.id_servicio_p) AS veces, "
         "SUM(sp.cantidad) AS unidades, SUM(sp.total) AS ingresos "
         "FROM servicio_prestado sp "
         "JOIN servicio s ON s.id_servicio=sp.id_servicio "
         "WHERE sp.estado='pagado' AND MONTH(sp.fecha)=MONTH(CURDATE()) "
         "GROUP BY s.id_servicio ORDER BY ingresos DESC"),

        ("💸  Gastos del mes",
         "SELECT categoria, COUNT(*) AS registros, SUM(monto) AS total "
         "FROM gasto WHERE MONTH(fecha)=MONTH(CURDATE()) "
         "GROUP BY categoria ORDER BY total DESC"),

        ("⭐  Mejores clientes",
         "SELECT CONCAT(c.nombre,' ',IFNULL(c.apellidos,'')) AS cliente, "
         "c.tipo, COUNT(v.id_venta) AS compras, SUM(v.total) AS total_gastado "
         "FROM cliente c "
         "JOIN venta v ON v.id_cliente=c.id_cliente AND v.estado='pagada' "
         "GROUP BY c.id_cliente ORDER BY total_gastado DESC LIMIT 10"),

        ("🗒  Log de auditoría",
         "SELECT id_auditoria, tabla, operacion, id_registro, descripcion, "
         "DATE_FORMAT(fecha,'%d/%m/%Y %H:%i') AS fecha_hora "
         "FROM auditoria ORDER BY fecha DESC LIMIT 100"),
    ]

    def __init__(self, master):
        super().__init__(master)
        self._build()

    def _build(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar de reportes
        side = ctk.CTkScrollableFrame(self, width=230,
                                       fg_color=SIDE_BG,
                                       corner_radius=0)
        side.grid(row=0, column=0, sticky="nsew")

        ctk.CTkLabel(side, text="REPORTES",
                     font=("Trebuchet MS", 11, "bold"),
                     text_color=TEAL_MID).pack(
                         pady=(18, 6), padx=12)

        for label, sql in self.REPORTES:
            ctk.CTkButton(
                side, text=label, anchor="w",
                fg_color="transparent",
                hover_color=SIDE_HOVER,
                text_color=TEXT_LIGHT,
                font=FONT_SM, height=40, corner_radius=8,
                command=lambda s=sql, l=label: self._ejecutar(l, s)
            ).pack(fill="x", padx=8, pady=2)

        # Área de resultado
        right = ctk.CTkFrame(self, fg_color=MINT, corner_radius=0)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)

        self._titulo_frame = ctk.CTkFrame(right, fg_color=TEAL_LIGHT,
                                           height=48)
        self._titulo_frame.grid(row=0, column=0, sticky="ew",
                                 padx=16, pady=12)
        self._titulo_frame.grid_propagate(False)
        self.lbl_titulo = ctk.CTkLabel(
            self._titulo_frame,
            text="  Selecciona un reporte del menú izquierdo",
            font=FONT_H2, text_color=TEXT_MED)
        self.lbl_titulo.pack(side="left", padx=14, pady=10)

        self._resultado = ctk.CTkFrame(right, fg_color="transparent")
        self._resultado.grid(row=1, column=0, sticky="nsew",
                              padx=16, pady=(0, 16))
        self._resultado.grid_rowconfigure(0, weight=1)
        self._resultado.grid_columnconfigure(0, weight=1)

        self._tabla_rpt = None

    def _ejecutar(self, label, sql):
        self.lbl_titulo.configure(text=f"  {label}", text_color=TEAL_DARK)
        try:
            rows, cols = query(sql, fetch=True)
            if self._tabla_rpt:
                self._tabla_rpt.destroy()
            self._tabla_rpt = StyledTable(self._resultado, cols)
            self._tabla_rpt.grid(row=0, column=0, sticky="nsew")
            self._tabla_rpt.cargar(rows)
        except Error as e:
            self.mostrar_error(e)


# ════════════════════════════════════════════════════════════
#  VENTANA DE LOGIN
# ════════════════════════════════════════════════════════════

class LoginWindow(ctk.CTk):
    """Pantalla de inicio de sesión."""

    ICONOS_PUESTO = {
        "Dueño":     "👑",
        "Encargado": "🔑",
        "Cajero":    "🧾",
        "Ayudante":  "🛠",
    }

    def __init__(self):
        super().__init__()
        self.title("El Lápiz Feliz — Iniciar sesión")
        self.geometry("460x560")
        self.resizable(False, False)
        self.configure(fg_color=MINT)
        self._build()

    def _build(self):
        # ── Banner superior ───────────────────────────────────
        banner = ctk.CTkFrame(self, fg_color=SIDE_BG,
                               corner_radius=0, height=180)
        banner.pack(fill="x")
        banner.pack_propagate(False)
        ctk.CTkLabel(banner, text="📎",
                     font=("Segoe UI Emoji", 52)).pack(pady=(24, 4))
        ctk.CTkLabel(banner, text="El Lápiz Feliz",
                     font=("Georgia", 18, "bold"),
                     text_color=WHITE).pack()
        ctk.CTkLabel(banner, text="Sistema de Gestión",
                     font=FONT_SM, text_color=TEAL_MID).pack(pady=(2, 0))

        # ── Tarjeta de login ──────────────────────────────────
        card = ctk.CTkFrame(self, fg_color=WHITE, corner_radius=16,
                             border_width=1, border_color=BORDER)
        card.pack(fill="both", expand=True, padx=30, pady=24)

        ctk.CTkLabel(card, text="Acceso de empleados",
                     font=FONT_H2,
                     text_color=TEAL_DARK).pack(pady=(22, 14))

        # Usuario
        ctk.CTkLabel(card, text="Usuario", font=FONT_SM,
                     text_color=TEXT_MED, anchor="w").pack(
                         fill="x", padx=28)
        self.ent_usuario = ctk.CTkEntry(
            card, placeholder_text="Ingresa tu usuario",
            width=360, height=40,
            fg_color=TEAL_LIGHT, border_color=TEAL_MID,
            text_color=TEXT_DARK, font=FONT_B)
        self.ent_usuario.pack(padx=28, pady=(2, 10))

        # Contraseña
        ctk.CTkLabel(card, text="Contraseña", font=FONT_SM,
                     text_color=TEXT_MED, anchor="w").pack(
                         fill="x", padx=28)
        self.ent_pass = ctk.CTkEntry(
            card, placeholder_text="••••••••",
            width=360, height=40, show="•",
            fg_color=TEAL_LIGHT, border_color=TEAL_MID,
            text_color=TEXT_DARK, font=FONT_B)
        self.ent_pass.pack(padx=28, pady=(2, 6))

        self.lbl_error = ctk.CTkLabel(card, text="",
                                       font=FONT_XS,
                                       text_color=RED_ERR)
        self.lbl_error.pack()

        # Botón entrar
        self.btn_login = ctk.CTkButton(
            card, text="  Entrar →", height=42,
            fg_color=TEAL, hover_color=TEAL_DARK,
            font=("Trebuchet MS", 13, "bold"),
            command=self._intentar_login)
        self.btn_login.pack(padx=28, pady=(4, 10), fill="x")

        ctk.CTkLabel(card, text="Contacta al administrador si olvidaste tu contraseña.",
                     font=FONT_XS, text_color=TEXT_MUTED,
                     wraplength=320).pack(pady=(0, 16))

        # Bind Enter
        self.ent_usuario.bind("<Return>", lambda _: self.ent_pass.focus())
        self.ent_pass.bind("<Return>",   lambda _: self._intentar_login())

    def _intentar_login(self):
        usuario = self.ent_usuario.get().strip()
        contrasena = self.ent_pass.get()

        if not usuario or not contrasena:
            self.lbl_error.configure(text="⚠  Completa usuario y contraseña.")
            return

        try:
            rows, _ = query(
                "SELECT id_empleado, nombre, apellidos, puesto "
                "FROM empleado "
                "WHERE usuario=%s AND contrasena=%s AND activo=1",
                (usuario, sha256(contrasena)), fetch=True)
        except Error as e:
            self.lbl_error.configure(
                text=f"Error de BD: {e}")
            return

        if not rows:
            self.lbl_error.configure(
                text="✖  Usuario o contraseña incorrectos.")
            self.ent_pass.delete(0, "end")
            return

        id_emp, nombre, apellidos, puesto = rows[0]
        Sesion.iniciar(id_emp, f"{nombre} {apellidos}", puesto)

        icono = self.ICONOS_PUESTO.get(puesto, "👤")
        messagebox.showinfo(
            "Bienvenido",
            f"{icono}  Hola, {nombre}!\n"
            f"Puesto: {puesto.capitalize()}")

        self.destroy()
        app = App()
        app.mainloop()


# ════════════════════════════════════════════════════════════
#  VENTANA PRINCIPAL
# ════════════════════════════════════════════════════════════

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Papelería El Lápiz Feliz — Sistema de Gestión")
        self.geometry("1300x800")
        self.minsize(1100, 680)
        self.configure(fg_color=MINT)
        self._panels = {}
        self._build()

    ICONOS_PUESTO = {
        "Dueño":     "👑",
        "Encargado": "🔑",
        "Cajero":    "🧾",
        "Ayudante":  "🛠",
    }

    def _build(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ── Sidebar ──────────────────────────────────────────
        sidebar = ctk.CTkFrame(self, width=210,
                                fg_color=SIDE_BG, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        # Logo / branding
        logo_frame = ctk.CTkFrame(sidebar, fg_color=TEAL_DARK,
                                   corner_radius=0, height=110)
        logo_frame.pack(fill="x")
        logo_frame.pack_propagate(False)
        ctk.CTkLabel(logo_frame, text="📎",
                     font=("Segoe UI Emoji", 38)).pack(pady=(14, 2))
        ctk.CTkLabel(logo_frame, text="El Lápiz Feliz",
                     font=("Georgia", 13, "bold"),
                     text_color=WHITE).pack()
        ctk.CTkLabel(logo_frame, text="Sistema de Gestión",
                     font=FONT_XS, text_color=TEAL_MID).pack(pady=(0, 10))

        # Separador
        ctk.CTkFrame(sidebar, height=1,
                     fg_color=TEAL).pack(fill="x")

        # Info de sesión
        sesion_frame = ctk.CTkFrame(sidebar, fg_color="#0c3b38",
                                     corner_radius=8)
        sesion_frame.pack(fill="x", padx=8, pady=(10, 4))
        icono = self.ICONOS_PUESTO.get(Sesion.puesto, "👤")
        ctk.CTkLabel(sesion_frame,
                     text=f"{icono}  {Sesion.nombre}",
                     font=FONT_XS, text_color=TEAL_MID,
                     wraplength=180).pack(padx=8, pady=(6, 0))
        ctk.CTkLabel(sesion_frame,
                     text=Sesion.puesto.capitalize(),
                     font=("Trebuchet MS", 10, "bold"),
                     text_color=ACCENT).pack(padx=8, pady=(0, 6))

        nav_wrap = ctk.CTkScrollableFrame(
            sidebar, fg_color="transparent", corner_radius=0)
        nav_wrap.pack(fill="both", expand=True, pady=8)

        self._nav_btns = {}

        # Todos los módulos posibles
        todos_nav = [
            ("dashboard",   "📊", "Dashboard"),
            ("ventas",      "🛒", "Ventas"),
            ("productos",   "📦", "Productos"),
            ("clientes",    "👤", "Clientes"),
            ("empleados",   "🧑‍💼","Empleados"),
            ("proveedores", "🚚", "Proveedores"),
            ("compras",     "📥", "Compras"),
            ("reportes",    "📈", "Reportes"),
            ("mi_perfil",   "⚙️", "Mi Perfil"),
        ]
        modulos_ok = Sesion.modulos()

        for key, icon, label in todos_nav:
            # "mi_perfil" siempre visible para todos los roles
            if key != "mi_perfil" and key not in modulos_ok:
                continue   # ocultar módulos sin permiso
            b = ctk.CTkButton(
                nav_wrap,
                text=f"  {icon}   {label}",
                anchor="w", height=44,
                fg_color="transparent",
                hover_color=SIDE_HOVER,
                text_color=TEXT_LIGHT,
                font=FONT_B, corner_radius=8,
                command=lambda k=key: self._mostrar(k))
            b.pack(fill="x", padx=8, pady=2)
            self._nav_btns[key] = b

        # Footer
        footer = ctk.CTkFrame(sidebar, fg_color=TEAL_DARK,
                               corner_radius=0, height=70)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        ctk.CTkLabel(footer, text="v2.0  ·  MySQL + Python",
                     font=FONT_XS, text_color=TEAL_MID).pack(pady=(6, 0))
        ctk.CTkButton(footer, text="⚙  Config BD", height=26,
                      fg_color="transparent",
                      hover_color=SIDE_HOVER,
                      text_color=TEAL_MID, font=FONT_XS,
                      command=self._config_bd).pack()
        ctk.CTkButton(footer, text="🚪  Cerrar sesión", height=26,
                      fg_color="transparent",
                      hover_color="#7f1d1d",
                      text_color="#fca5a5", font=FONT_XS,
                      command=self._cerrar_sesion).pack()

        # ── Área de contenido ─────────────────────────────────
        self.content = ctk.CTkFrame(self, fg_color=MINT, corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        self._mostrar("dashboard")

    def _mostrar(self, key):
        # Resaltar botón activo
        for k, b in self._nav_btns.items():
            if k == key:
                b.configure(fg_color=TEAL, text_color=WHITE)
            else:
                b.configure(fg_color="transparent", text_color=TEXT_LIGHT)

        # Carga perezosa de paneles
        if key not in self._panels:
            clases = {
                "dashboard":   DashboardPanel,
                "productos":   ProductosPanel,
                "clientes":    ClientesPanel,
                "empleados":   EmpleadosPanel,
                "proveedores": ProveedoresPanel,
                "ventas":      VentasPanel,
                "compras":     ComprasPanel,
                "reportes":    ReportesPanel,
                "mi_perfil":   MiPerfilPanel,
            }
            try:
                self._panels[key] = clases[key](self.content)
                self._panels[key].grid(row=0, column=0, sticky="nsew")
            except Error as e:
                messagebox.showerror(
                    "Error de conexión",
                    f"No se pudo conectar a la base de datos:\n{e}\n\n"
                    "Verifica la configuración en DB_CONFIG.")
                return

        for k, p in self._panels.items():
            if k == key:
                p.tkraise()

    def _config_bd(self):
        if not Sesion.puede("gestionar_empleados"):
            messagebox.showwarning("Acceso denegado",
                                   "Solo el administrador puede cambiar la configuración de BD.")
            return
        dlg = FormDialog(self, "Configuración de Base de Datos", [
            ("Host",         "host"),
            ("Usuario",      "user"),
            ("Contraseña",   "password"),
            ("Base de datos","database"),
        ])
        d = dlg.get()
        if d:
            DB_CONFIG.update(d)
            for p in self._panels.values():
                p.destroy()
            self._panels.clear()
            messagebox.showinfo("✔  Configuración guardada",
                                "Configuración actualizada. Reconectando…")
            self._mostrar("dashboard")

    def _cerrar_sesion(self):
        if messagebox.askyesno("Cerrar sesión",
                               "¿Deseas cerrar la sesión actual?"):
            Sesion.cerrar()
            self.destroy()
            login = LoginWindow()
            login.mainloop()


# ════════════════════════════════════════════════════════════
#  ENTRADA
# ════════════════════════════════════════════════════════════

if __name__ == "__main__":
    login = LoginWindow()
    login.mainloop()
