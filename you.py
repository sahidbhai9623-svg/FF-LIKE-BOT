import telebot, time, requests, json, os, threading

# 🔑 Apna bot token yaha daalo
TOKEN = "8306735583:AAFYHBcu6DOctzzjQL5tXxrNcMRBDtgpZSM"
bot = telebot.TeleBot(TOKEN)

# 🛠 Admin list (jo VIP add kar sakte hain)
ADMINS = [5020572759]  # <-- apna Telegram ID daalo

# 🔹 Real API URL
API_URL = "https://freefire-api-demo.vercel.app/send_requests"

# 🛠 VIP Data File
VIP_FILE = "vip_data.json"

# ------------------ Load VIP Data ------------------
def load_vip():
    if os.path.exists(VIP_FILE):
        with open(VIP_FILE, "r") as f:
            return json.load(f)
    return {}

# ------------------ Save VIP Data ------------------
def save_vip():
    with open(VIP_FILE, "w") as f:
        json.dump(VIP_USERS, f)

# 🔹 Load data from file
VIP_USERS = load_vip()

# ------------------ Auto Cleaner with Notification ------------------
def auto_cleaner():
    while True:
        now = time.time()
        removed = []
        for uid, data in list(VIP_USERS.items()):
            if now > data["expiry"]:   # Agar expiry cross ho gayi
                removed.append(uid)
                try:
                    bot.send_message(chat_id=int(uid), text="⚠️ Your VIP has expired.")
                except:
                    print(f"⚠️ Could not notify user {uid}")
                del VIP_USERS[uid]
        if removed:
            save_vip()
            print(f"🗑 Removed expired VIPs and notified: {removed}")
        time.sleep(3600)  # हर 1 घंटे में चेक करेगा

# ------------------ /start COMMAND ------------------
@bot.message_handler(commands=['start'])
def start_command(message):
    bot.reply_to(message, 
        "🤖 Welcome to Free Fire Auto Like Bot!\n\n"
        "👉 Use /help to know how to use this bot.")

# ------------------ /help COMMAND ------------------
@bot.message_handler(commands=['help'])
def help_command(message):
    user_id = str(message.from_user.id)
    if user_id in VIP_USERS:
        data = VIP_USERS[user_id]
        expiry = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(data["expiry"]))
        bot.reply_to(message,
            f"🤖 <b>BOT HELP MENU</b>\n\n"
            f"🔹 Use this command to get likes:\n"
            f"<code>/like region uid</code>\n\n"
            f"📌 Example: <code>/like ind 3822920378</code>\n\n"
            f"🌟 <b>Your VIP Status</b>\n"
            f"📅 Expiry: <code>{expiry}</code>\n"
            f"🎯 Remaining Limit: <code>{data['limit']}</code>",
            parse_mode="HTML")
    else:
        bot.reply_to(message,
            "🤖 <b>BOT HELP MENU</b>\n\n"
            "🔹 Use this command to get likes:\n"
            "<code>/like region uid</code>\n\n"
            "📌 Example: <code>/like ind 3822920378</code>\n\n"
            "❌ You are not VIP. Contact admin to get VIP access.",
            parse_mode="HTML")

# ------------------ /vipadd COMMAND ------------------
@bot.message_handler(commands=['vipadd'])
def vipadd_command(message):
    user_id = message.from_user.id
    if user_id not in ADMINS:
        bot.reply_to(message, "❌ You are not allowed to use this command.")
        return
    
    try:
        args = message.text.split()
        target_id = str(args[1])     # user_id (string key)
        days = int(args[2])          # validity days
        limit = int(args[3])         # request limit

        expiry = time.time() + days * 24 * 60 * 60
        VIP_USERS[target_id] = {"expiry": expiry, "limit": limit}
        save_vip()

        bot.reply_to(message, 
            f"✅ VIP Added Successfully!\n\n"
            f"🆔 User ID: <code>{target_id}</code>\n"
            f"📅 Expiry: {days} days\n"
            f"🎯 Limit: {limit}",
            parse_mode="HTML")
    except:
        bot.reply_to(message, "⚠️ Usage: /vipadd user_id days limit")

# ------------------ /vipinfo COMMAND ------------------
@bot.message_handler(commands=['vipinfo'])
def vipinfo_command(message):
    user_id = str(message.from_user.id)
    if user_id in VIP_USERS:
        data = VIP_USERS[user_id]
        expiry = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(data["expiry"]))
        bot.reply_to(message,
            f"🌟 <b>VIP STATUS</b>\n\n"
            f"🆔 User ID: <code>{user_id}</code>\n"
            f"📅 Expiry: <code>{expiry}</code>\n"
            f"🎯 Remaining Limit: <code>{data['limit']}</code>",
            parse_mode="HTML")
    else:
        bot.reply_to(message, "❌ You are not VIP. Contact admin to get VIP access.")

# ------------------ /like COMMAND ------------------
@bot.message_handler(commands=['like'])
def like_command(message):
    user_id = str(message.from_user.id)

    # Check VIP
    if user_id not in VIP_USERS:
        bot.reply_to(message, "❌ You are not VIP. Contact admin.")
        return

    data = VIP_USERS[user_id]
    if time.time() > data["expiry"]:
        del VIP_USERS[user_id]
        save_vip()
        bot.reply_to(message, "⚠️ Your VIP has expired.")
        return

    if data["limit"] <= 0:
        bot.reply_to(message, "⚠️ Your VIP limit is over.")
        return

    try:
        args = message.text.split()
        region = args[1]
        uid = args[2]

        msg = bot.reply_to(message, "⏳ Processing your request...")

        # Call API
        params = {"uid": uid, "region": region}
        response = requests.get(API_URL, params=params)
        result = response.text if response.ok else "❌ API Error"

        # Update limit
        VIP_USERS[user_id]["limit"] -= 1
        save_vip()

        bot.edit_message_text(
            chat_id=message.chat.id, 
            message_id=msg.message_id,
            text=f"✅ Like Sent!\n\n"
                 f"🆔 UID: {uid}\n"
                 f"🌍 Region: {region}\n"
                 f"📊 Result: {result}\n\n"
                 f"🎯 Remaining Limit: {VIP_USERS[user_id]['limit']}"
        )
    except:
        bot.reply_to(message, "⚠️ Usage: /like region uid")

# ------------------ Run Bot ------------------
print("🚀 Bot is running with Auto-Save + Auto-Cleaner + VIP Notifications...")
threading.Thread(target=auto_cleaner, daemon=True).start()
bot.infinity_polling()
