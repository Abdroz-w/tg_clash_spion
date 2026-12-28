import telebot
from telebot import types
import random
import threading
import time as time_module

TOKEN = '9018261099:AAGBY6FG8uL7TcGRpQ3qGyoI9Wfov9rGW4Q'
bot = telebot.TeleBot(TOKEN)

# ==================== МЕНЮ КОМАНД (ВИДЖЕТЫ) ====================
# Команды для группового чата
group_commands = [
    types.BotCommand(command="newgame", description="🎮 Создать новую игру"),
    types.BotCommand(command="join", description="👥 Присоединиться к игре"),
    types.BotCommand(command="startgame", description="▶️ Начать игру"),
    types.BotCommand(command="time", description="⏰ Сколько осталось времени"),
]

# Команды для личных сообщений
private_commands = [
    types.BotCommand(command="start", description="👋 Начать работу с ботом"),
    types.BotCommand(command="help", description="❓ Помощь и правила игры"),
]

# Устанавливаем меню для разных типов чатов
bot.set_my_commands(group_commands, scope=types.BotCommandScopeAllGroupChats())
bot.set_my_commands(private_commands, scope=types.BotCommandScopeAllPrivateChats())

# ==================== ДАННЫЕ ИГРЫ ====================

CR_CARDS = [
    "Hog Rider (Кабан)", "P.E.K.K.A", "Goblin Barrel (Бочка с гоблинами)", 
    "Mega Knight (Мегарыцарь)", "Wizard (Маг)", "Valkyrie (Валькирия)", 
    "Prince (Принц)", "Baby Dragon (Малыш дракон)", "Electro Wizard (Электромаг)",
    "Log (Бревно)", "Fireball (Файербол)", "Arrows (Стрелы)"
]

GAME_DURATION = 300
games = {}

class Game:
    def __init__(self, chat_id, host_id):
        self.chat_id = chat_id
        self.host_id = host_id
        self.players = {}
        self.card = None
        self.spy_id = None
        self.state = 'lobby'
        self.timer = None
        self.time_left = 0
        self.start_time = 0

# ==================== КОМАНДЫ ====================

@bot.message_handler(commands=['start'])
def start_private(message):
    bot.send_message(message.chat.id, 
                     "👋 <b>Привет! Я бот для игры в Шпиона по Clash Royale!</b> 🏆\n\n"
                     "📜 <b>Правила:</b>\n"
                     "1️⃣ Добавь меня в групповой чат\n"
                     "2️⃣ Напиши /newgame в группе\n"
                     "3️⃣ Пусть друзья напишут /join\n"
                     "4️⃣ Ведущий пишет /startgame\n"
                     "5️⃣ Я напишу каждому его роль в ЛС\n\n"
                     "🕵️ Один из вас станет Шпионом и должен угадать карту!\n"
                     "🃏 Остальные — мирные жители с одной картой.\n\n"
                     "⏰ На всё про всё — 5 минут!")

@bot.message_handler(commands=['help'])
def help_private(message):
    bot.send_message(message.chat.id,
                     "❓ <b>Помощь</b>\n\n"
                     "🎮 <b>Команды в группе:</b>\n"
                     "/newgame — создать игру\n"
                     "/join — присоединиться\n"
                     "/startgame — начать (минимум 3 игрока)\n"
                     "/time — посмотреть время\n\n"
                     "🕵️ <b>Если ты шпион:</b>\n"
                     "• Получишь кнопки с картами в ЛС\n"
                     "• Нажми на карту, которую хочешь угадать\n"
                     "• Если угадал — победа!\n\n"
                     "🃏 <b>Если ты мирный:</b>\n"
                     "• Получишь свою карту в ЛС\n"
                     "• Обсуждай в группе и вычисли шпиона!\n\n"
                     "⚠️ <b>ВАЖНО:</b> Каждый игрок должен написать мне /start в ЛС, "
                     "иначе я не смогу выдать ему роль!")

@bot.message_handler(commands=['newgame'])
def new_game(message):
    if message.chat.type == 'private':
        bot.reply_to(message, "Эту команду нужно писать в групповом чате! 🏠")
        return

    chat_id = message.chat.id
    if chat_id in games and games[chat_id].state != 'finished':
        bot.reply_to(message, "Игра уже создана! Используйте /join 🎮")
        return

    games[chat_id] = Game(chat_id, message.from_user.id)
    games[chat_id].players[message.from_user.id] = {
        'name': message.from_user.first_name,
        'username': message.from_user.username
    }
    
    bot.reply_to(message, 
                 f"🎮 <b>Игра создана!</b>\n\n"
                 f"👤 {message.from_user.first_name} уже в лобби.\n"
                 f"📝 Используйте /join, чтобы присоединиться.\n"
                 f"👥 Минимум игроков: 3\n"
                 f"▶️ Для старта: /startgame")

@bot.message_handler(commands=['join'])
def join_game(message):
    chat_id = message.chat.id
    if chat_id not in games:
        bot.reply_to(message, "❌ Нет активной игры. Напишите /newgame")
        return
    
    game = games[chat_id]
    if game.state != 'lobby':
        bot.reply_to(message, "⚠️ Игра уже началась!")
        return

    if message.from_user.id in game.players:
        bot.reply_to(message, "✅ Вы уже в игре!")
        return

    game.players[message.from_user.id] = {
        'name': message.from_user.first_name,
        'username': message.from_user.username
    }
    
    bot.reply_to(message, 
                 f"✅ <b>{message.from_user.first_name}</b> присоединился!\n"
                 f"👥 Игроков: {len(game.players)}")

@bot.message_handler(commands=['startgame'])
def start_game(message):
    chat_id = message.chat.id
    if chat_id not in games:
        bot.reply_to(message, "❌ Нет активной игры.")
        return

    game = games[chat_id]
    
    if game.state != 'lobby':
        bot.reply_to(message, "⚠️ Игра уже началась или завершена.")
        return

    if len(game.players) < 3:
        bot.reply_to(message, 
                     f"❌ Недостаточно игроков!\n"
                     f"Нужно минимум 3, сейчас: {len(game.players)}.")
        return

    game.card = random.choice(CR_CARDS)
    player_ids = list(game.players.keys())
    game.spy_id = random.choice(player_ids)
    game.state = 'playing'
    
    game.start_time = time_module.time()
    game.time_left = GAME_DURATION
    start_timer(chat_id)

    bot.send_message(chat_id, 
                     f"🤫 <b>Игра началась!</b>\n\n"
                     f"📨 Карты розданы в личные сообщения.\n"
                     f"⏰ У вас есть <b>{GAME_DURATION // 60} минут</b> на обсуждение!\n"
                     f"📱 Проверьте ЛС с ботом!")

    for user_id, player_data in game.players.items():
        try:
            if user_id == game.spy_id:
                markup = types.InlineKeyboardMarkup()
                for card in CR_CARDS:
                    markup.add(types.InlineKeyboardButton(card, callback_data=f"guess_{card}"))
                
                bot.send_message(user_id, 
                                 f"🕵️‍♂️ <b>Вы — ШПИОН!</b>\n\n"
                                 f"Остальные игроки получили карту из Clash Royale.\n"
                                 f"⏰ У вас {GAME_DURATION // 60} минут, чтобы угадать карту!\n\n"
                                 f"👇 Выберите карту:", 
                                 reply_markup=markup)
            else:
                bot.send_message(user_id, 
                                 f"🃏 <b>Ваша карта из Clash Royale:</b>\n\n"
                                 f"⭐️ <b>{game.card}</b> ⭐️\n\n"
                                 f"🤫 Не показывайте экран! Найдите шпиона.")
        except Exception as e:
            bot.send_message(chat_id, 
                             f"⚠️ Не смог написать игроку <b>{player_data['name']}</b>.\n"
                             f"Он должен написать мне /start в ЛС!")

@bot.message_handler(commands=['time'])
def check_time(message):
    chat_id = message.chat.id
    if chat_id not in games:
        bot.reply_to(message, "❌ Нет активной игры.")
        return
    
    game = games[chat_id]
    if game.state != 'playing':
        bot.reply_to(message, "⚠️ Сейчас нет идущей игры.")
        return
    
    elapsed = int(time_module.time() - game.start_time)
    left = max(0, GAME_DURATION - elapsed)
    minutes = left // 60
    seconds = left % 60
    
    bot.reply_to(message, f"⏰ Осталось: <b>{minutes}:{seconds:02d}</b>")

# ==================== ТАЙМЕР ====================

def start_timer(chat_id):
    game = games[chat_id]
    
    reminders = [
        (GAME_DURATION - 60, "⏰ Осталась <b>1 минута</b>! Поторопитесь!"),
        (GAME_DURATION - 120, "⏰ Осталось <b>2 минуты</b>!"),
        (GAME_DURATION - 180, "⏰ Осталось <b>3 минуты</b>! Шпион, решай!"),
        (GAME_DURATION - 240, "⏰ Осталась <b>4 минуты</b>! Финал!"),
        (GAME_DURATION, None)
    ]
    
    for delay, msg in reminders:
        if msg:
            t = threading.Timer(delay, send_reminder, args=[chat_id, msg])
            t.start()
        else:
            game.timer = threading.Timer(delay, time_is_up, args=[chat_id])
            game.timer.start()

def send_reminder(chat_id, message_text):
    if chat_id in games and games[chat_id].state == 'playing':
        bot.send_message(chat_id, message_text)

def time_is_up(chat_id):
    if chat_id not in games:
        return
    
    game = games[chat_id]
    if game.state != 'playing':
        return
    
    game.state = 'finished'
    
    spy_name = "Неизвестно"
    if game.spy_id in game.players:
        spy_data = game.players[game.spy_id]
        spy_name = spy_data['name']
        if spy_data.get('username'):
            spy_name = f"@{spy_data['username']} ({spy_name})"
    
    bot.send_message(chat_id, 
                     f"🛑 <b>ВРЕМЯ ВЫШЛО!</b>\n\n"
                     f"🕵️‍♂️ Шпион был: <b>{spy_name}</b>\n"
                     f"🃏 Карта была: <b>{game.card}</b>\n\n"
                     f"🎉 Мирные жители победили!\n"
                     f"Чтобы начать новую игру: /newgame")

# ==================== УГАДЫВАНИЕ ====================

@bot.callback_query_handler(func=lambda call: call.data.startswith('guess_'))
def handle_guess(call):
    spy_game = None
    for chat_id, game in games.items():
        if game.spy_id == call.from_user.id and game.state == 'playing':
            spy_game = game
            break

    if not spy_game:
        bot.answer_callback_query(call.id, "Игра не найдена или уже завершена!")
        return

    guessed_card = call.data.replace('guess_', '')
    
    if guessed_card == spy_game.card:
        bot.answer_callback_query(call.id, "✅ ВЕРНО! Вы угадали карту!")
        
        if spy_game.timer:
            spy_game.timer.cancel()
        
        spy_game.state = 'finished'
        bot.send_message(spy_game.chat_id, 
                         f"🏆 <b>ШПИОН ПОБЕДИЛ!</b>\n"
                         f"Игрок {call.from_user.first_name} угадал карту: <b>{spy_game.card}</b>!\n\n"
                         f"Чтобы начать новую игру: /newgame")
    else:
        bot.answer_callback_query(call.id, "❌ Неверно! Попробуйте другую карту.")
        bot.send_message(call.from_user.id, "❌ Неверно! Это не та карта. Попробуйте еще раз.")

# ==================== ЗАПУСК ====================

if __name__ == '__main__':
    print("🤖 Бот запущен...")
    print("📋 Меню команд установлено!")
    bot.infinity_polling(timeout=10, long_polling_timeout=5)
