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
)

from logica import balance, balance_en_bs, texto_movimientos, texto_resumen_categorias
from tasa import tasa_dia

load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN")
OWNER_ID = int(os.getenv("TELEGRAM_USER_ID", "0"))


# ---------- Teclados (los botones) ----------

def teclado_menu():
    return InlineKeyboardMarkup(
        [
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


def teclado_volver():
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("⬅️ Menú", callback_data="menu")]]
    )


# ---------- Pantallas (qué texto y qué botones salen) ----------

async def pantalla(dato):
    """Recibe el callback_data del botón y devuelve (texto, teclado)."""

    if dato == "menu":
        return "¿Qué quieres hacer?", teclado_menu()

    if dato == "tasas":
        tasas = await asyncio.to_thread(tasa_dia)
        if tasas["dolar"] == 0:
            return "No pude obtener las tasas. Intenta más tarde.", teclado_volver()
        texto = (
            f"💵 Dólar: {tasas['dolar']:,.2f} Bs\n"
            f"💶 Euro: {tasas['euro']:,.2f} Bs"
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
        filtro = dato.split("_", 1)[1]  # "todos", "ingreso" o "gasto"
        return texto_movimientos(filtro), teclado_movimientos()

    if dato == "gastos":
        tasas = await asyncio.to_thread(tasa_dia)
        return texto_resumen_categorias(tasas["dolar"]), teclado_volver()

    return "Opción no válida.", teclado_volver()


# ---------- Handlers (lo que Telegram ejecuta) ----------

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("Este bot es privado.")
        return
    await update.message.reply_text("¿Qué quieres hacer?", reply_markup=teclado_menu())


async def on_boton(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()  # quita el "relojito" del botón

    if query.from_user.id != OWNER_ID:
        return

    texto, teclado = await pantalla(query.data)
    try:
        await query.edit_message_text(texto, reply_markup=teclado)
    except BadRequest:
        pass  # pasa si tocas un botón y el mensaje queda idéntico


def main():
    if not TOKEN:
        raise SystemExit("Falta TELEGRAM_TOKEN en el archivo .env")
    if not OWNER_ID:
        raise SystemExit("Falta TELEGRAM_USER_ID en el archivo .env")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CallbackQueryHandler(on_boton))

    print("Bot en marcha... (Ctrl+C para detener)")
    app.run_polling()


if __name__ == "__main__":
    main()