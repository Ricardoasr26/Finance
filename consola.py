from logica import (
    agregar_trans,
    balance,
    balance_en_bs,
    movimientos,
    resumen_por_categoria,
)
from tasa import tasa_dia

tasas = tasa_dia()


def preguntar_otro():
    """Pregunta si quiere repetir la acción. True = añadir otro, False = menú."""
    while True:
        respuesta = input(
            "\n¿Qué deseas hacer? [A] Añadir otro  [M] Volver al menú: "
        ).lower()
        if respuesta == "a":
            return True
        if respuesta == "m":
            return False
        print("Escribe A o M.")


def ver_movimientos():
    """Submenú para elegir qué movimientos ver."""
    while True:
        print("\n--- VER MOVIMIENTOS ---")
        print("1. Ingresos y gastos")
        print("2. Solo ingresos")
        print("3. Solo gastos")
        print("4. Volver al menú")
        opcion = input("Elige una opcion: ")

        if opcion == "1":
            movimientos("todos")
        elif opcion == "2":
            movimientos("ingreso")
        elif opcion == "3":
            movimientos("gasto")
        elif opcion == "4":
            break
        else:
            print("Opcion no valida.")


def registrar_transaccion(tipo, tasa_dolar):
    """Pide los datos; escribir '0' en monto, categoría o descripción vuelve al menú."""
    print("----------------------------------------")
    print(f"Registrando {tipo.upper()} (escribe 0 en cualquier paso para volver)")

    while True:
        monto_txt = input("Ingresa el monto en $: ").strip()
        if monto_txt == "0":
            return False

        try:
            monto = float(monto_txt)
        except ValueError:
            print("El monto debe ser un número (o 0 para volver).")
            continue

        if monto <= 0:
            print("El monto debe ser mayor a 0.")
            continue

        break

    categoria = input("Categoria: ").strip()
    if categoria == "0":
        return False

    descripcion = input("Descripcion: ").strip()
    if descripcion == "0":
        return False

    agregar_trans(monto, tipo, categoria, descripcion, tasa_dolar)

    print("----------------------------------------")
    print(f"Monto: ${monto:,.2f} (≈ {monto * tasa_dolar:,.2f} Bs)")
    print(f"Categoria: {categoria} \nDescripcion: {descripcion}")
    print(f"Saldo actual: ${balance():,.2f} (≈ {balance_en_bs(tasa_dolar):,.2f} Bs)")
    return True


if __name__ == "__main__":
    while True:
        tasa_dolar = tasas["dolar"]
        total_usd = balance()

        print("\n--- MENÚ PRINCIPAL ---")
        print(f"Tasa dólar: {tasa_dolar:,.2f} Bs | Euro: {tasas['euro']:,.2f} Bs")
        print(
            f"Saldo total actual: ${total_usd:,.2f} (≈ {balance_en_bs(tasa_dolar):,.2f} Bs)"
        )
        print("1. Agregar ingreso")
        print("2. Agregar gasto")
        print("3. Ver movimientos")
        print("4. Actualizar tasas")
        print("5. Salir")

        try:
            accion = int(input("Elige que deseas realizar: "))
        except ValueError:
            print("Selecciona una opcion que aparezca en pantalla")
            continue

        if accion == 1 or accion == 2:
            tipo = "ingreso" if accion == 1 else "gasto"
            while True:
                registrar_transaccion(tipo, tasa_dolar)
                if not preguntar_otro():
                    break

        elif accion == 3:
            movimientos()

        elif accion == 4:
            tasas = tasa_dia()
            print("Tasas actualizadas.")

        elif accion == 5:
            salir = input("Estas seguro que quieres salir?: [S] [N]: \n").lower()
            if salir == "s":
                break

        else:
            print("Opcion no valida.")
