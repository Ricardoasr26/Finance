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


def movimientos(filtro="todos", limite=10, tasa_dolar=0):
    while True:
        volver_a_movimientos = False
        transacciones = cargar_trans()

        if filtro != "todos":
            transacciones = [t for t in transacciones if t["tipo"].lower() == filtro]

        titulos = {"todos": "TODOS", "ingreso": "INGRESOS", "gasto": "GASTOS"}
        print(f"----MOVIMIENTOS ({titulos[filtro]})----")

        if not transacciones:
            print("No hay movimientos para mostrar.")
            return

        recientes = transacciones[::-1][:limite]

        for i, t in enumerate(recientes, start=1):
            signo = "+" if t["tipo"].lower() == "ingreso" else "-"

            tasa = t.get("tasa_dolar", 0.0)
            fecha = t.get("fecha", "Sin fecha")
            en_bs = f" | Bs {t['monto'] * tasa:,.2f}" if tasa else ""
            print(
                f"{i}. [{signo}] ${t['monto']:.2f}{en_bs} | {fecha} | "
                f"Cat: {t['categoria']} | Desc: {t['descripcion']}"
            )

        print(f"\nMostrando {len(recientes)} de {len(transacciones)}.")

        while True:
            print("----------------------------------------")
            accion = (
                input("Filtrar por categoria [c] | Volver al menú [0]: ")
                .strip()
                .lower()
            )
            print("----------------------------------------")

            if accion == "0" or accion == "":
                return

            if accion == "c":
                mostrar_resumen_categorias(tasa_dolar)

                while True:
                    print("----------------------------------------")
                    destino = (
                        input("¿Volver a movimientos [m] o al menú principal [0]? ")
                        .strip()
                        .lower()
                    )

                    if destino == "m":
                        volver_a_movimientos = True
                        break
                    if destino == "0":
                        volver_a_movimientos = False
                        break

                    print("Opción no válida. Escribe 'm' para movimientos o '0' para el menú principal.")

                break

            print("Opción no válida. Escribe 'c' o '0'.")

        if volver_a_movimientos:
            continue

        return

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


def mostrar_resumen_categorias(tasa_dolar):

    datos = resumen_por_categoria()
    print("\n--- GASTOS ACUMULADOS POR CATEGORÍA ---")

    if not datos:
        print("Aún no tienes gastos registrados.")
        return

    total_general = 0.0
    for i, (cat, total_cat, cantidad) in enumerate(datos, start=1):
        total_general += total_cat
        bs_texto = f" (≈ {total_cat * tasa_dolar:,.2f} Bs)" if tasa_dolar > 0 else ""
        etiqueta_mov = "movimiento" if cantidad == 1 else "movimientos"
        print(f"{i}. {cat}: ${total_cat:,.2f}{bs_texto} [{cantidad} {etiqueta_mov}]")

    print("----------------------------------------")
    bs_total = f" (≈ {total_general * tasa_dolar:,.2f} Bs)" if tasa_dolar > 0 else ""
    print(f"Total gastado: ${total_general:,.2f}{bs_total}")


def normalizar_cat(categoria):
    clear = "".join(categoria.strip().split())
    return clear.capitalize() if clear else "Sin categoria"
