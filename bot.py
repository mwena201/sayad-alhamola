import os
import sqlite3
from datetime import datetime
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

TOKEN = os.getenv("BOT_TOKEN")
DB = "loads.db"

# حالات التسجيل
DRIVER_TYPE, DRIVER_CITY, DRIVER_DEST, DRIVER_CAPACITY = range(4)
LOAD_FROM, LOAD_TO, LOAD_TYPE, LOAD_WEIGHT, LOAD_TRUCK, LOAD_PRICE = range(10, 16)


def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS drivers (
            user_id INTEGER PRIMARY KEY,
            name TEXT,
            truck_type TEXT,
            city TEXT,
            destination TEXT,
            capacity REAL,
            created_at TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS loads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            load_from TEXT,
            load_to TEXT,
            cargo_type TEXT,
            weight REAL,
            truck_type TEXT,
            price REAL,
            status TEXT DEFAULT 'available',
            created_at TEXT
        )
    """)

    conn.commit()
    conn.close()


def menu():
    return ReplyKeyboardMarkup(
        [
            ["🚛 تسجيل كسائق", "📦 إضافة حمولة"],
            ["🔎 البحث عن حمولة", "📋 حمولاتي"],
            ["👤 بياناتي", "ℹ️ المساعدة"],
        ],
        resize_keyboard=True
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🚛 أهلاً بك في *صياد الحمولة*\n\n"
        "نساعد السائقين في العثور على الحمولات المناسبة، "
        "ونساعد أصحاب الحمولات في الوصول إلى السائق المناسب.\n\n"
        "اختر من القائمة:",
        reply_markup=menu(),
        parse_mode="Markdown"
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🚛 *صياد الحمولة*\n\n"
        "للسائق:\n"
        "1️⃣ سجل بيانات شاحنتك\n"
        "2️⃣ حدد موقعك ووجهتك\n"
        "3️⃣ ابحث عن الحمولة المناسبة\n\n"
        "لصاحب الحمولة:\n"
        "أضف الحمولة وسيبحث النظام عن الشاحنات المناسبة.",
        parse_mode="Markdown"
    )


# ---------------- السائق ----------------

async def driver_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🚛 ما نوع شاحنتك؟\n\n"
        "مثال: براد، تريلا، سطحه، قلاب"
    )
    return DRIVER_TYPE


async def driver_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["truck_type"] = update.message.text
    await update.message.reply_text("📍 أين موقعك الحالي؟")
    return DRIVER_CITY


async def driver_city(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["city"] = update.message.text
    await update.message.reply_text("🎯 إلى أين متجه؟")
    return DRIVER_DEST


async def driver_dest(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["destination"] = update.message.text
    await update.message.reply_text("⚖️ كم أقصى وزن تستطيع حمله بالطن؟")
    return DRIVER_CAPACITY


async def driver_capacity(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        capacity = float(update.message.text)
    except ValueError:
        await update.message.reply_text("اكتب الوزن بالأرقام، مثال: 25")
        return DRIVER_CAPACITY

    user = update.effective_user

    conn = db()
    conn.execute("""
        INSERT OR REPLACE INTO drivers
        (user_id, name, truck_type, city, destination, capacity, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        user.id,
        user.full_name,
        context.user_data["truck_type"],
        context.user_data["city"],
        context.user_data["destination"],
        capacity,
        datetime.now().isoformat()
    ))
    conn.commit()
    conn.close()

    await update.message.reply_text(
        "✅ تم تسجيل بيانات شاحنتك بنجاح!\n\n"
        f"🚛 النوع: {context.user_data['truck_type']}\n"
        f"📍 من: {context.user_data['city']}\n"
        f"🎯 إلى: {context.user_data['destination']}\n"
        f"⚖️ الحمولة: {capacity} طن",
        reply_markup=menu()
    )

    return ConversationHandler.END


# ---------------- إضافة حمولة ----------------

async def load_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📍 من أين التحميل؟")
    return LOAD_FROM


async def load_from(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["load_from"] = update.message.text
    await update.message.reply_text("🎯 إلى أين التفريغ؟")
    return LOAD_TO


async def load_to(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["load_to"] = update.message.text
    await update.message.reply_text("📦 ما نوع البضاعة؟")
    return LOAD_TYPE


async def load_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["cargo_type"] = update.message.text
    await update.message.reply_text("⚖️ كم الوزن بالطن؟")
    return LOAD_WEIGHT


async def load_weight(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        float(update.message.text)
    except ValueError:
        await update.message.reply_text("اكتب الوزن بالأرقام، مثال: 20")
        return LOAD_WEIGHT

    context.user_data["weight"] = float(update.message.text)

    await update.message.reply_text(
        "🚛 ما نوع الشاحنة المطلوبة؟\n\n"
        "مثال: براد، تريلا، سطحه"
    )
    return LOAD_TRUCK


async def load_truck(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["load_truck"] = update.message.text
    await update.message.reply_text("💰 كم الأجرة بالريال؟")
    return LOAD_PRICE


async def load_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        price = float(update.message.text)
    except ValueError:
        await update.message.reply_text("اكتب السعر بالأرقام، مثال: 3000")
        return LOAD_PRICE

    context.user_data["price"] = price

    user = update.effective_user

    conn = db()
    cursor = conn.execute("""
        INSERT INTO loads
        (user_id, load_from, load_to, cargo_type, weight,
         truck_type, price, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'available', ?)
    """, (
        user.id,
        context.user_data["load_from"],
        context.user_data["load_to"],
        context.user_data["cargo_type"],
        context.user_data["weight"],
        context.user_data["load_truck"],
        price,
        datetime.now().isoformat()
    ))

    load_id = cursor.lastrowid
    conn.commit()

    # البحث عن السائقين المطابقين
    drivers = conn.execute("""
        SELECT * FROM drivers
        WHERE city LIKE ?
        AND destination LIKE ?
        AND capacity >= ?
        AND truck_type LIKE ?
    """, (
        f"%{context.user_data['load_from']}%",
        f"%{context.user_data['load_to']}%",
        context.user_data["weight"],
        f"%{context.user_data['load_truck']}%"
    )).fetchall()

    conn.close()

    await update.message.reply_text(
        f"✅ تم تسجيل الحمولة رقم #{load_id}\n\n"
        f"📍 {context.user_data['load_from']} → {context.user_data['load_to']}\n"
        f"📦 {context.user_data['cargo_type']}\n"
        f"⚖️ {context.user_data['weight']} طن\n"
        f"🚛 {context.user_data['load_truck']}\n"
        f"💰 {price:,.0f} ريال\n\n"
        f"🔎 تم العثور على {len(drivers)} سائق مطابق.",
        reply_markup=menu()
    )

    # إرسال التنبيه للسائقين
    for driver in drivers:
        try:
            await context.bot.send_message(
                chat_id=driver["user_id"],
                text=(
                    "🚨 *حمولة مناسبة لشاحنتك!*\n\n"
                    f"📍 {context.user_data['load_from']} → "
                    f"{context.user_data['load_to']}\n"
                    f"📦 {context.user_data['cargo_type']}\n"
                    f"⚖️ {context.user_data['weight']} طن\n"
                    f"🚛 {context.user_data['load_truck']}\n"
                    f"💰 {price:,.0f} ريال\n\n"
                    f"🆔 رقم الحمولة: #{load_id}\n\n"
                    "📞 تواصل مع صاحب الحمولة بعد التأكد من التفاصيل."
                ),
                parse_mode="Markdown"
            )
        except Exception:
            pass

    return ConversationHandler.END


# ---------------- البحث ----------------

async def search_loads(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    conn = db()
    driver = conn.execute(
        "SELECT * FROM drivers WHERE user_id = ?",
        (user.id,)
    ).fetchone()

    if not driver:
        conn.close()
        await update.message.reply_text(
            "⚠️ سجل بيانات شاحنتك أولًا من زر «🚛 تسجيل كسائق»."
        )
        return

    loads = conn.execute("""
        SELECT * FROM loads
        WHERE status = 'available'
        AND load_from LIKE ?
        AND load_to LIKE ?
        AND weight <= ?
    """, (
        f"%{driver['city']}%",
        f"%{driver['destination']}%",
        driver["capacity"]
    )).fetchall()

    conn.close()

    if not loads:
        await update.message.reply_text(
            "🔎 لم نجد حمولة مطابقة حاليًا.\n\n"
            "سنطور لاحقًا التنبيهات التلقائية وحمولة الرجعة."
        )
        return

    text = "🚛 *الحمولات المناسبة لك:*\n\n"

    for load in loads[:10]:
        text += (
            f"🆔 #{load['id']}\n"
            f"📍 {load['load_from']} → {load['load_to']}\n"
            f"📦 {load['cargo_type']}\n"
            f"⚖️ {load['weight']} طن\n"
            f"🚛 {load['truck_type']}\n"
            f"💰 {load['price']:,.0f} ريال\n"
            "────────────\n"
        )

    await update.message.reply_text(text, parse_mode="Markdown")


async def my_loads(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    conn = db()
    loads = conn.execute(
        "SELECT * FROM loads WHERE user_id = ? ORDER BY id DESC LIMIT 10",
        (user.id,)
    ).fetchall()
    conn.close()

    if not loads:
        await update.message.reply_text("📋 ليس لديك حمولات مسجلة.")
        return

    text = "📋 *آخر حمولاتك:*\n\n"

    for load in loads:
        text += (
            f"#{load['id']} — "
            f"{load['load_from']} → {load['load_to']}\n"
            f"💰 {load['price']:,.0f} ريال — {load['status']}\n\n"
        )

    await update.message.reply_text(text, parse_mode="Markdown")


async def my_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    conn = db()
    driver = conn.execute(
        "SELECT * FROM drivers WHERE user_id = ?",
        (user.id,)
    ).fetchone()
    conn.close()

    if not driver:
        await update.message.reply_text(
            "لم تسجل بيانات سائق بعد."
        )
        return

    await update.message.reply_text(
        "👤 *بياناتك المسجلة*\n\n"
        f"🚛 الشاحنة: {driver['truck_type']}\n"
        f"📍 الموقع: {driver['city']}\n"
        f"🎯 الوجهة: {driver['destination']}\n"
        f"⚖️ الحمولة: {driver['capacity']} طن",
        parse_mode="Markdown"
    )


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text == "🚛 تسجيل كسائق":
        return await driver_start(update, context)

    if text == "📦 إضافة حمولة":
        return await load_start(update, context)

    if text == "🔎 البحث عن حمولة":
        await search_loads(update, context)
        return ConversationHandler.END

    if text == "📋 حمولاتي":
        await my_loads(update, context)
        return ConversationHandler.END

    if text == "👤 بياناتي":
        await my_data(update, context)
        return ConversationHandler.END

    if text == "ℹ️ المساعدة":
        await help_cmd(update, context)
        return ConversationHandler.END


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN غير موجود")

    init_db()

    app = Application.builder().token(TOKEN).build()

    driver_conv = ConversationHandler(
        entry_points=[
            MessageHandler(
                filters.Regex("^🚛 تسجيل كسائق$"),
                driver_start
            )
        ],
        states={
            DRIVER_TYPE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, driver_type)
            ],
            DRIVER_CITY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, driver_city)
            ],
            DRIVER_DEST: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, driver_dest)
            ],
            DRIVER_CAPACITY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, driver_capacity)
            ],
        },
        fallbacks=[]
    )

    load_conv = ConversationHandler(
        entry_points=[
            MessageHandler(
                filters.Regex("^📦 إضافة حمولة$"),
                load_start
            )
        ],
        states={
            LOAD_FROM: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, load_from)
            ],
            LOAD_TO: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, load_to)
            ],
            LOAD_TYPE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, load_type)
            ],
            LOAD_WEIGHT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, load_weight)
            ],
            LOAD_TRUCK: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, load_truck)
            ],
            LOAD_PRICE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, load_price)
            ],
        },
        fallbacks=[]
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(driver_conv)
    app.add_handler(load_conv)
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, button_handler)
    )

    print("صياد الحمولة يعمل...")
    app.run_polling()


if __name__ == "__main__":
    main()
