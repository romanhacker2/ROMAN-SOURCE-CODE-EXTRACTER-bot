import os
import re
import json
import time
import requests
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    filters, ContextTypes, CallbackQueryHandler
)
from bs4 import BeautifulSoup

# ===== CONFIG =====
BOT_TOKEN = os.environ.get("BOT_TOKEN", "9283206541:AAE4FYyI_Z2aM8CyKQBjCuviGqvqeXFAYkg")
ADMIN_ID = 8770641679
OWNER_LINK = "https://t.me/blackhathacker404"
MENU_IMAGE = "https://files.catbox.moe/s0e8yh.png"
CHANNEL = "https://t.me/romanhacker2"
GROUP = "https://t.me/romanhackerchatgroup"
CHANNEL_ID = "@romanhacker2"
GROUP_ID = "@romanhackerchatgroup"

USERS_FILE = "users.json"
STATS_FILE = "stats.json"
BANNED_FILE = "banned.json"
MAINT_FILE = "maintenance.txt"
COOLDOWN_FILE = "cooldown.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"
}

# ===== HELPERS =====
def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r") as f:
                return json.load(f)
        except:
            return default
    return default

def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

def is_maintenance():
    return os.path.exists(MAINT_FILE)

def set_maintenance(on):
    if on:
        open(MAINT_FILE, "w").write("1")
    elif os.path.exists(MAINT_FILE):
        os.remove(MAINT_FILE)

users = load_json(USERS_FILE, {})
stats = load_json(STATS_FILE, {"total_downloads": 0, "urls": []})
banned = load_json(BANNED_FILE, [])
cooldown = {}

def is_banned(uid):
    return str(uid) in banned

def register_user(uid, username, first_name):
    uid = str(uid)
    if uid not in users:
        users[uid] = {
            "username": username or "",
            "first_name": first_name or "",
            "joined": time.time(),
            "downloads": 0,
        }
        save_json(USERS_FILE, users)

# ===== FORCE JOIN =====
async def check_join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    try:
        ch = await context.bot.get_chat_member(CHANNEL_ID, uid)
        gr = await context.bot.get_chat_member(GROUP_ID, uid)
        ch_ok = ch.status in ("member", "administrator", "creator")
        gr_ok = gr.status in ("member", "administrator", "creator")
        return ch_ok and gr_ok
    except:
        return False

def join_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 Join Channel", url=CHANNEL)],
        [InlineKeyboardButton("👥 Join Group", url=GROUP)],
        [InlineKeyboardButton("✅ Joined - Verify", callback_data="verify")],
    ])

def main_menu():
    kb = [
        [InlineKeyboardButton("📥 Download HTML", callback_data="help_html"),
         InlineKeyboardButton("👁 View Text", callback_data="help_view")],
        [InlineKeyboardButton("🔗 Links", callback_data="help_links"),
         InlineKeyboardButton("🖼 Images", callback_data="help_images")],
        [InlineKeyboardButton("📊 Meta", callback_data="help_meta"),
         InlineKeyboardButton("🏷 Tags", callback_data="help_tags")],
        [InlineKeyboardButton("📄 Source Code", callback_data="help_source")],
        [InlineKeyboardButton("👑 Owner", url=OWNER_LINK),
         InlineKeyboardButton("📢 Channel", url=CHANNEL)],
    ]
    return InlineKeyboardMarkup(kb)

def back_menu():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="back")]])

def admin_menu():
    kb = [
        [InlineKeyboardButton("👥 List Users", callback_data="ad_listusers"),
         InlineKeyboardButton("📊 Stats", callback_data="ad_stats")],
        [InlineKeyboardButton("🔧 Maintenance", callback_data="ad_maint")],
        [InlineKeyboardButton("🔙 Back", callback_data="back")],
    ]
    return InlineKeyboardMarkup(kb)

# ===== /start =====
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    register_user(u.id, u.username, u.first_name)

    if is_banned(u.id):
        await update.message.reply_text("⛔ Aap banned ho. Admin se contact karo.")
        return

    if not await check_join(update, context):
        await update.message.reply_text(
            "👑 *ROMAN SOURCE CODE EXTRACTOR* 👑\n\n"
            "Bot use karne ke liye pehle **Channel** aur **Group** join karo:",
            parse_mode="Markdown",
            reply_markup=join_kb()
        )
        return

    caption = (
        "👑 *ROMAN SOURCE CODE EXTRACTOR BOT* 👑\n\n"
        "🌐 Public website ka **URL** bhejo, main HTML source code nikal ke file bhej dunga.\n\n"
        "📥 Full HTML file\n👁 Text preview\n🔗 Links\n🖼 Images\n📊 Meta\n🏷 Tags\n📄 Raw source\n\n"
        "👇 *Command choose karo:*"
    )
    await update.message.reply_photo(
        photo=MENU_IMAGE,
        caption=caption,
        parse_mode="Markdown",
        reply_markup=main_menu()
    )

# ===== CALLBACK =====
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    d = q.data
    u = q.from_user

    if d == "verify":
        if await check_join(update, context):
            await q.edit_message_text("✅ Verified! Ab /start bhejo.")
        else:
            await q.edit_message_text("❌ Abhi join nahi kiya. Pehle join karo.", reply_markup=join_kb())
        return

    if d.startswith("ad_"):
        if u.id != ADMIN_ID:
            await q.answer("⛔ Access Denied!", show_alert=True)
            return

        if d == "ad_listusers":
            txt = f"👥 *Total Users:* {len(users)}\n\n"
            for uid, info in list(users.items())[-20:]:
                txt += f"• `{uid}` — @{info.get('username','')} ({info.get('downloads',0)} dl)\n"
            await q.edit_message_text(txt[:4000], parse_mode="Markdown", reply_markup=back_menu())

        elif d == "ad_stats":
            txt = (
                f"📊 *Global Stats*\n\n"
                f"👥 Users: {len(users)}\n"
                f"📥 Total downloads: {stats.get('total_downloads',0)}\n"
                f"🚫 Banned: {len(banned)}\n"
                f"🔧 Maintenance: {'ON' if is_maintenance() else 'OFF'}"
            )
            await q.edit_message_text(txt, parse_mode="Markdown", reply_markup=back_menu())

        elif d == "ad_maint":
            set_maintenance(not is_maintenance())
            await q.edit_message_text(
                f"🔧 Maintenance: *{'ON' if is_maintenance() else 'OFF'}*",
                parse_mode="Markdown",
                reply_markup=back_menu()
            )
        return

    helps = {
        "help_html": "📥 *Download HTML*\n\nURL bhejo, main HTML file download karke bhej dunga.",
        "help_view": "👁 *View Text*\n\nURL bhejo, clean text dikhaunga.",
        "help_links": "🔗 *Links*\n\nURL bhejo, saare links nikal ke dunga.",
        "help_images": "🖼 *Images*\n\nURL bhejo, saare image URLs.",
        "help_meta": "📊 *Meta*\n\nTitle, description, keywords, OG tags.",
        "help_tags": "🏷 *Tags*\n\nSaare HTML tags list.",
        "help_source": "📄 *Source Code*\n\nRaw HTML ka first 3000 chars preview.",
    }

    if d in helps:
        await q.edit_message_caption(caption=helps[d], parse_mode="Markdown", reply_markup=back_menu())
    elif d == "back":
        caption = "👑 *ROMAN SOURCE CODE EXTRACTOR BOT* 👑\n\nURL bhejo ya command choose karo:"
        await q.edit_message_caption(caption=caption, parse_mode="Markdown", reply_markup=main_menu())

# ===== FETCH =====
def fetch_html(url):
    if not url.startswith("http"):
        url = "https://" + url
    r = requests.get(url, headers=HEADERS, timeout=15)
    return r.text, r.status_code, url

# ===== URL HANDLER =====
async def url_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    url = update.message.text.strip()

    if not re.match(r"^(https?://|www\.)", url):
        return

    if is_banned(u.id):
        await update.message.reply_text("⛔ Aap banned ho.")
        return

    if is_maintenance() and u.id != ADMIN_ID:
        await update.message.reply_text("🔧 Bot maintenance mein hai. Thodi der baad try karo.")
        return

    if not await check_join(update, context):
        await update.message.reply_text("⚠️ Pehle channel aur group join karo!", reply_markup=join_kb())
        return

    uid = str(u.id)
    now = time.time()
    if uid in cooldown and now - cooldown[uid] < 10:
        await update.message.reply_text("⏳ Thoda wait karo (10 sec cooldown)...")
        return
    cooldown[uid] = now

    msg = await update.message.reply_text("⏳ Fetching HTML...")

    try:
        html, status, url = fetch_html(url)
        soup = BeautifulSoup(html, "lxml")

        domain = re.sub(r"[^a-zA-Z0-9]", "_", url.split("//")[-1].split("/")[0])
        fname = f"{domain}.html"
        with open(fname, "w", encoding="utf-8") as f:
            f.write(html)

        text = re.sub(r"\n{2,}", "\n", soup.get_text("\n", strip=True))
        links = sorted(set(a["href"] for a in soup.find_all("a", href=True)))
        imgs = sorted(set(i["src"] for i in soup.find_all("img", src=True)))
        tags = sorted(set(t.name for t in soup.find_all()))
        title = soup.title.string.strip() if soup.title and soup.title.string else "N/A"
        desc = soup.find("meta", attrs={"name": "description"})
        kw = soup.find("meta", attrs={"name": "keywords"})

        summary = (
            f"✅ *Done!* Status: `{status}`\n\n"
            f"📏 HTML size: {len(html)} bytes\n"
            f"🔗 Links: {len(links)}\n"
            f"🖼 Images: {len(imgs)}\n"
            f"🏷 Tags: {len(tags)}\n"
            f"👑 Title: `{title[:80]}`\n\n"
            f"📄 *Text preview (500 chars):*\n"
            f"```\n{text[:500]}\n```"
        )
        await msg.edit_text(summary, parse_mode="Markdown")

        await update.message.reply_document(
            document=open(fname, "rb"),
            filename=fname,
            caption=f"📥 *HTML file:* `{url}`",
            parse_mode="Markdown"
        )

        if len(links) > 20 or len(imgs) > 20:
            detail = f"🔗 LINKS ({len(links)})\n" + "\n".join(links)
            detail += f"\n\n🖼 IMAGES ({len(imgs)})\n" + "\n".join(imgs)
            with open("details.txt", "w", encoding="utf-8") as f:
                f.write(detail)
            await update.message.reply_document(document=open("details.txt", "rb"), filename="details.txt")
            os.remove("details.txt")

        os.remove(fname)

        stats["total_downloads"] = stats.get("total_downloads", 0) + 1
        stats.setdefault("urls", []).append({"url": url, "uid": uid, "time": time.time()})
        stats["urls"] = stats["urls"][-100:]
        save_json(STATS_FILE, stats)

        users[uid]["downloads"] = users[uid].get("downloads", 0) + 1
        save_json(USERS_FILE, users)

    except requests.exceptions.RequestException as e:
        await msg.edit_text(f"❌ Fetch error: {str(e)}")
    except Exception as e:
        await msg.edit_text(f"❌ Error: {str(e)}")

# ===== USER COMMANDS =====
async def owner(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"👑 *ROMAN HACKER* 👑\n\n"
        f"💬 Buy/Contact: {OWNER_LINK}\n"
        f"📢 Channel: {CHANNEL}\n"
        f"👥 Group: {GROUP}",
        parse_mode="Markdown"
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)

async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    uid = str(u.id)
    if uid not in users:
        await update.message.reply_text("Pehle /start bhejo.")
        return
    info = users[uid]
    await update.message.reply_text(
        f"📊 *Aapke Stats*\n\n"
        f"👤 Name: {info.get('first_name','')}\n"
        f"📥 Downloads: {info.get('downloads',0)}\n"
        f"🆓 Access: Free (unlimited)",
        parse_mode="Markdown"
    )

# ===== ADMIN COMMANDS =====
async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ Access Denied!")
        return
    await update.message.reply_text(
        "👑 *Admin Panel*\n\nChoose option:",
        parse_mode="Markdown",
        reply_markup=admin_menu()
    )

async def listusers(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    txt = f"👥 *Total Users:* {len(users)}\n\n"
    for uid, info in list(users.items())[-30:]:
        txt += f"• `{uid}` — @{info.get('username','')} ({info.get('downloads',0)} dl)\n"
    await update.message.reply_text(txt[:4000], parse_mode="Markdown")

async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Usage: `/broadcast <message>`", parse_mode="Markdown")
        return
    msg = " ".join(context.args)
    sent, failed = 0, 0
    for uid in users.keys():
        try:
            await context.bot.send_message(int(uid), f"📢 *Announcement*\n\n{msg}", parse_mode="Markdown")
            sent += 1
        except:
            failed += 1
    await update.message.reply_text(f"✅ Sent: {sent}, Failed: {failed}")

async def banuser(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Usage: `/banuser <id>`", parse_mode="Markdown")
        return
    uid = context.args[0]
    if uid not in banned:
        banned.append(uid)
        save_json(BANNED_FILE, banned)
    await update.message.reply_text(f"✅ `{uid}` banned.", parse_mode="Markdown")

async def unbanuser(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Usage: `/unbanuser <id>`", parse_mode="Markdown")
        return
    uid = context.args[0]
    if uid in banned:
        banned.remove(uid)
        save_json(BANNED_FILE, banned)
    await update.message.reply_text(f"✅ `{uid}` unbanned.", parse_mode="Markdown")

async def maintenance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Usage: `/maintenance on/off`", parse_mode="Markdown")
        return
    set_maintenance(context.args[0].lower() == "on")
    await update.message.reply_text(f"🔧 Maintenance: *{'ON' if is_maintenance() else 'OFF'}*", parse_mode="Markdown")

# ===== MAIN =====
def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("owner", owner))
    app.add_handler(CommandHandler("stats", stats_cmd))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CommandHandler("listusers", listusers))
    app.add_handler(CommandHandler("broadcast", broadcast))
    app.add_handler(CommandHandler("banuser", banuser))
    app.add_handler(CommandHandler("unbanuser", unbanuser))
    app.add_handler(CommandHandler("maintenance", maintenance))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, url_handler))
    print("✅ ROMAN SOURCE CODE EXTRACTOR BOT started...")
    app.run_polling()

if __name__ == "__main__":
    main()
