import json
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
data_file = os.path.join(BASE_DIR, "data", "transacciones.json")


def cargar_trans():
    if not os.path.exists(data_file):
        return []

    try:
        with open(data_file, "r", encoding="UTF-8") as file:
            return json.load(file)
    except json.JSONDecodeError:
        return []


def guardar_trans(transacciones):
    os.makedirs(os.path.dirname(data_file), exist_ok=True)
    with open(data_file, "w", encoding="utf-8") as file:
        json.dump(transacciones, file, indent=4, ensure_ascii=False)


def agregar_trans(monto, tipo, categoria, descripcion, tasa_dolar=0.0):

    monto_float = float(monto)
    if monto_float <= 0:
        print("El monto a ingresar debe ser mayor a 0.0$")
        return False
    transacciones = cargar_trans()

    nueva = {
        "monto": float(monto),
        "tipo": tipo,
        "categoria": categoria,
        "descripcion": descripcion,
        "tasa_dolar": float(tasa_dolar),
        "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }

    transacciones.append(nueva)
    guardar_trans(transacciones)
    return True


def balance():
    """Saldo total en dólares."""
    total = 0.0
    for t in cargar_trans():
        if t["tipo"].lower() == "ingreso":
            total += t["monto"]
        else:
            total -= t["monto"]
    return total


def balance_en_bs(tasa_dolar):

    return balance() * tasa_dolar


def texto_movimientos(filtro="todos", limite=10):
    """Igual que movimientos(), pero devuelve el texto en vez de imprimirlo."""
    transacciones = cargar_trans()

    if filtro != "todos":
        transacciones = [t for t in transacciones if t["tipo"].lower() == filtro]

    if not transacciones:
        return "No hay movimientos para mostrar."

    titulos = {"todos": "TODOS", "ingreso": "INGRESOS", "gasto": "GASTOS"}
    lineas = [f"MOVIMIENTOS ({titulos[filtro]})", ""]

    recientes = transacciones[::-1][:limite]

    for i, t in enumerate(recientes, start=1):
        signo = "+" if t["tipo"].lower() == "ingreso" else "-"
        tasa = t.get("tasa_dolar", 0.0)
        en_bs = f" | Bs {t['monto'] * tasa:,.2f}" if tasa else ""
        lineas.append(
            f"{i}. [{signo}] ${t['monto']:.2f}{en_bs}\n"
            f"    {t.get('fecha', 'Sin fecha')} | {t['categoria']} | {t['descripcion']}"
        )

    lineas.append(f"\nMostrando {len(recientes)} de {len(transacciones)}.")
    return "\n".join(lineas)


def resumen_por_categoria():

    acumulado = {}

    for t in cargar_trans():
        if t.get("tipo", "").lower() != "gasto":
            continue

        cat = normalizar_cat(t.get("categoria", ""))
        monto = float(t.get("monto", 0.0))

        if cat not in acumulado:
            acumulado[cat] = {"total": 0.0, "cantidad": 0}

        acumulado[cat]["total"] += monto
        acumulado[cat]["cantidad"] += 1

    ordenado = sorted(
        acumulado.items(),
        key=lambda item: item[1]["total"],
        reverse=True,
    )
    return [(cat, datos["total"], datos["cantidad"]) for cat, datos in ordenado]


def texto_resumen_categorias(tasa_dolar=0.0):
   
    datos = resumen_por_categoria()

    if not datos:
        return "Aún no tienes gastos registrados."

    lineas = ["GASTOS POR CATEGORÍA", ""]
    total_general = 0.0

    for i, (cat, total_cat, cantidad) in enumerate(datos, start=1):
        total_general += total_cat
        bs = f" (≈ {total_cat * tasa_dolar:,.2f} Bs)" if tasa_dolar > 0 else ""
        etiqueta = "movimiento" if cantidad == 1 else "movimientos"
        lineas.append(f"{i}. {cat}: ${total_cat:,.2f}{bs} [{cantidad} {etiqueta}]")

    bs_total = f" (≈ {total_general * tasa_dolar:,.2f} Bs)" if tasa_dolar > 0 else ""
    lineas.append(f"\nTotal gastado: ${total_general:,.2f}{bs_total}")
    return "\n".join(lineas)




def normalizar_cat(categoria):
    clear = "".join(categoria.strip().split())
    return clear.capitalize() if clear else "Sin categoria"

def categorias_usadas():
    
    usadas = {normalizar_cat(t.get("categoria", "")) for t in cargar_trans()}
    usadas.discard("Sin categoria")
    return usadas

def ultima_transaccion():
    
    transacciones = cargar_trans()
    return transacciones[-1] if transacciones else None


def eliminar_ultima():
    
    transacciones = cargar_trans()
    if not transacciones:
        return None

    eliminada = transacciones.pop()
    guardar_trans(transacciones)
    return eliminada
