import asyncio
import os

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.error import BadRequest
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from logica import (
    balance,
    balance_en_bs,
    categorias_usadas,
    normalizar_cat,
    texto_movimientos,
    texto_resumen_categorias,
    agregar_trans,
    eliminar_ultima,
    ultima_transaccion,
)
from tasa import tasa_dia

load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN")
OWNER_ID = int(os.getenv("TELEGRAM_USER_ID", "0"))

CATEGORIAS_BASE = ["Casa", "Comida", "Ropa"]
MONTO, CATEGORIA, NUEVA_CAT, DESCRIPCION = range(4)


# ---------- Teclados ----------


def teclado_menu():
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("➕ Ingreso", callback_data="nuevo_ingreso"),
                InlineKeyboardButton("➖ Gasto", callback_data="nuevo_gasto"),
            ],
            [
                InlineKeyboardButton("↩️ Deshacer último", callback_data="deshacer")
            ],
            [
                InlineKeyboardButton("💵 Tasas", callback_data="tasas"),
                InlineKeyboardButton("💰 Saldo", callback_data="saldo"),
            ],
            [
                InlineKeyboardButton("📋 Movimientos", callback_data="mov"),
                InlineKeyboardButton("📊 Gastos", callback_data="gastos"),
            ],
        ]
    )


def teclado_movimientos():
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Todos", callback_data="mov_todos"),
                InlineKeyboardButton("Ingresos", callback_data="mov_ingreso"),
                InlineKeyboardButton("Gastos", callback_data="mov_gasto"),
            ],
            [InlineKeyboardButton("⬅️ Menú", callback_data="menu")],
        ]
    )


def lista_categorias():
    extra = sorted(categorias_usadas() - set(CATEGORIAS_BASE))
    return CATEGORIAS_BASE + extra


def teclado_categorias():
    botones = [
        InlineKeyboardButton(cat, callback_data=f"cat_{cat}")
        for cat in lista_categorias()
    ]
    filas = [botones[i : i + 2] for i in range(0, len(botones), 2)]
    filas.append([InlineKeyboardButton("➕ Otra", callback_data="nueva_cat")])
    filas.append([InlineKeyboardButton("❌ Cancelar", callback_data="cancelar")])
    return InlineKeyboardMarkup(filas)


def teclado_cancelar():
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("❌ Cancelar", callback_data="cancelar")]]
    )


def teclado_volver():
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("⬅️ Menú", callback_data="menu")]]
    )


def teclado_confirmar():
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🗑 Sí, eliminar", callback_data="deshacer_si"),
                InlineKeyboardButton("❌ No", callback_data="menu"),
            ]
        ]
    )


def texto_transaccion(t):
    signo = "+" if t["tipo"].lower() == "ingreso" else "-"
    return (
        f"[{signo}] ${t['monto']:,.2f}\n"
        f"Categoría: {t['categoria']}\n"
        f"Descripción: {t['descripcion']}\n"
        f"Fecha: {t.get('fecha', 'Sin fecha')}"
    )


async def pantalla(dato):

    if dato == "menu":
        return "¿Qué quieres hacer?", teclado_menu()

    if dato == "tasas":
        tasas = await asyncio.to_thread(tasa_dia)
        if tasas["dolar"] == 0:
            return "No pude obtener las tasas. Intenta más tarde.", teclado_volver()
        texto = (
            f"💵 Dólar: {tasas['dolar']:,.2f} Bs\n" f"💶 Euro: {tasas['euro']:,.2f} Bs"
        )
        return texto, teclado_volver()

    if dato == "saldo":
        tasas = await asyncio.to_thread(tasa_dia)
        texto = f"💰 Saldo: ${balance():,.2f}"
        if tasas["dolar"] > 0:
            texto += f"\n≈ {balance_en_bs(tasas['dolar']):,.2f} Bs"
        return texto, teclado_volver()

    if dato == "mov":
        return "¿Qué movimientos quieres ver?", teclado_movimientos()

    if dato.startswith("mov_"):
        filtro = dato.split("_", 1)[1]
        return texto_movimientos(filtro), teclado_movimientos()

    if dato == "gastos":
        tasas = await asyncio.to_thread(tasa_dia)
        return texto_resumen_categorias(tasas["dolar"]), teclado_volver()

    if dato == "deshacer":
        t = ultima_transaccion()
        if t is None:
            return "No hay movimientos para eliminar.", teclado_volver()
        return (
            "¿Eliminar este movimiento?\n\n" + texto_transaccion(t),
            teclado_confirmar(),
        )

    if dato == "deshacer_si":
        t = eliminar_ultima()
        if t is None:
            return "No hay movimientos para eliminar.", teclado_volver()
        return (
            "🗑 Eliminado:\n\n"
            + texto_transaccion(t)
            + f"\n\n💰 Saldo actual: ${balance():,.2f}"
        ), teclado_volver()

    return "Opción no válida.", teclado_volver()


# ---------- menu ----------


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("Este bot es privado.")
        return
    await update.message.reply_text("¿Qué quieres hacer?", reply_markup=teclado_menu())


async def on_boton(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.from_user.id != OWNER_ID:
        return

    texto, teclado = await pantalla(query.data)
    try:
        await query.edit_message_text(texto, reply_markup=teclado)
    except BadRequest:
        pass


# ---------- (ConversationHandler) ----------


async def comenzar(update, context):
    query = update.callback_query
    await query.answer()

    if query.from_user.id != OWNER_ID:
        return ConversationHandler.END

    context.user_data.clear()
    tipo = query.data.split("_", 1)[1]
    context.user_data["tipo"] = tipo

    await query.edit_message_text(
        f"Registrando {tipo}.\n\nEscribe el monto en $:",
        reply_markup=teclado_cancelar(),
    )
    return MONTO


async def recibir_monto(update, context):
    texto = update.message.text.strip().replace(",", ".")
    try:
        monto = float(texto)
    except ValueError:
        await update.message.reply_text(
            "El monto debe ser un número. Intenta de nuevo."
        )
        return MONTO

    if monto <= 0:
        await update.message.reply_text(
            "El monto debe ser mayor a 0. Intenta de nuevo."
        )
        return MONTO

    context.user_data["monto"] = monto
    await update.message.reply_text(
        "¿Qué categoría?", reply_markup=teclado_categorias()
    )
    return CATEGORIA


async def recibir_categoria(update, context):
    query = update.callback_query
    await query.answer()

    if query.data == "nueva_cat":
        await query.edit_message_text(
            "Escribe el nombre de la nueva categoría:",
            reply_markup=teclado_cancelar(),
        )
        return NUEVA_CAT

    categoria = query.data.split("_", 1)[1]
    context.user_data["categoria"] = categoria
    await query.edit_message_text(f"Categoría: {categoria}\n\nEscribe una descripción:")
    return DESCRIPCION


async def recibir_nueva_categoria(update, context):
    categoria = normalizar_cat(update.message.text)[:25]

    if categoria == "Sin categoria":
        await update.message.reply_text("Escribe un nombre válido para la categoría:")
        return NUEVA_CAT

    context.user_data["categoria"] = categoria
    await update.message.reply_text(
        f"Categoría: {categoria}\n\nEscribe una descripción:"
    )
    return DESCRIPCION


async def recibir_descripcion(update, context):
    descripcion = update.message.text.strip()
    datos = context.user_data

    tasas = await asyncio.to_thread(tasa_dia)
    tasa = tasas["dolar"]

    guardado = agregar_trans(
        datos["monto"], datos["tipo"], datos["categoria"], descripcion, tasa
    )

    if not guardado:
        await update.message.reply_text(
            "No se pudo guardar el movimiento.", reply_markup=teclado_menu()
        )
        datos.clear()
        return ConversationHandler.END

    texto = (
        f"✅ {datos['tipo'].capitalize()} guardado\n\n" f"Monto: ${datos['monto']:,.2f}"
    )
    if tasa > 0:
        texto += f" (≈ {datos['monto'] * tasa:,.2f} Bs)"
    texto += (
        f"\nCategoría: {datos['categoria']}"
        f"\nDescripción: {descripcion}"
        f"\n\n💰 Saldo actual: ${balance():,.2f}"
    )

    await update.message.reply_text(texto, reply_markup=teclado_menu())
    datos.clear()
    return ConversationHandler.END


async def cancelar(update, context):
    query = update.callback_query
    await query.answer()
    context.user_data.clear()
    await query.edit_message_text("¿Qué quieres hacer?", reply_markup=teclado_menu())
    return ConversationHandler.END


# ---------- Arranque ----------


def main():
    if not TOKEN:
        raise SystemExit("Falta TELEGRAM_TOKEN en el archivo .env")
    if not OWNER_ID:
        raise SystemExit("Falta TELEGRAM_USER_ID en el archivo .env")

    app = Application.builder().token(TOKEN).build()

    conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(comenzar, pattern="^nuevo_")],
        states={
            MONTO: [MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_monto)],
            CATEGORIA: [
                CallbackQueryHandler(recibir_categoria, pattern=r"^(cat_.+|nueva_cat)$")
            ],
            NUEVA_CAT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_nueva_categoria)
            ],
            DESCRIPCION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_descripcion)
            ],
        },
        fallbacks=[CallbackQueryHandler(cancelar, pattern="^cancelar$")],
    )

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(conv)
    app.add_handler(CallbackQueryHandler(on_boton))

    print("Bot en marcha... (Ctrl+C para detener)")
    app.run_polling()


if __name__ == "__main__":
    main()
