import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    CallbackQueryHandler,
    ContextTypes,
    ChatMemberHandler
)
import config
import database

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

pending_tags = {}

def is_owner(user_id: int) -> bool:
    return user_id == config.OWNER_ID

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if is_owner(user.id):
        await update.message.reply_html(
            f"你好，主人！\n\n"
            f"可用命令：\n"
            f"/authorize &lt;群ID&gt; &lt;是否互通(0/1)&gt; - 授权群\n"
            f"/unauthorize &lt;群ID&gt; - 取消授权\n"
            f"/listgroups - 查看已授权群\n"
            f"/help - 显示帮助"
        )
    else:
        await update.message.reply_text("你好！我是群成员标注机器人。")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    help_text = (
        "📋 使用说明\n\n"
        "标注方式：\n"
        "1. 发送 @用户名\n"
        "2. 转发用户消息\n"
        "3. 发送用户ID（纯数字）\n\n"
        "主人命令：\n"
        "/authorize &lt;群ID&gt; &lt;0/1&gt; - 授权群（0=隔离，1=互通）\n"
        "/unauthorize &lt;群ID&gt; - 取消授权\n"
        "/listgroups - 查看已授权群\n"
        "/help - 显示帮助"
    )
    await update.message.reply_text(help_text)

async def authorize(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not is_owner(user.id):
        await update.message.reply_text("你没有权限执行此命令！")
        return
    
    if len(context.args) &lt; 2:
        await update.message.reply_text("用法：/authorize &lt;群ID&gt; &lt;是否互通(0/1)&gt;")
        return
    
    try:
        group_id = int(context.args[0])
        is_shared = bool(int(context.args[1]))
        
        success = database.authorize_group(group_id, f"群{group_id}", is_shared)
        if success:
            await update.message.reply_text(f"✅ 群 {group_id} 已授权！{'数据互通' if is_shared else '数据隔离'}")
        else:
            await update.message.reply_text("❌ 授权失败！")
    except ValueError:
        await update.message.reply_text("参数错误！群ID必须是数字，是否互通是0或1")

async def unauthorize(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not is_owner(user.id):
        await update.message.reply_text("你没有权限执行此命令！")
        return
    
    if len(context.args) &lt; 1:
        await update.message.reply_text("用法：/unauthorize &lt;群ID&gt;")
        return
    
    try:
        group_id = int(context.args[0])
        database.unauthorize_group(group_id)
        await update.message.reply_text(f"✅ 群 {group_id} 已取消授权！")
    except ValueError:
        await update.message.reply_text("参数错误！群ID必须是数字")

async def list_groups(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not is_owner(user.id):
        await update.message.reply_text("你没有权限执行此命令！")
        return
    
    groups = database.get_all_authorized_groups()
    if not groups:
        await update.message.reply_text("没有已授权的群")
        return
    
    text = "📋 已授权的群：\n\n"
    for g in groups:
        text += f"• {g['group_name']} (ID: {g['group_id']})\n"
        text += f"  状态：{'数据互通' if g['is_shared'] else '数据隔离'}\n"
        text += f"  授权时间：{g['authorized_at']}\n\n"
    
    await update.message.reply_text(text)

async def check_group_authorization(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    if chat.type in ['group', 'supergroup']:
        if not database.is_group_authorized(chat.id):
            await update.effective_message.reply_text("本群未授权，机器人即将退出！")
            await context.bot.leave_chat(chat.id)

async def handle_chat_member(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_member_update = update.chat_member
    bot_id = context.bot.id
    
    if chat_member_update.new_chat_member.user.id == bot_id:
        chat = update.effective_chat
        if chat_member_update.new_chat_member.status in ['member', 'administrator']:
            if not database.is_group_authorized(chat.id):
                await context.bot.send_message(chat.id, "本群未授权，机器人即将退出！")
                await context.bot.leave_chat(chat.id)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    if chat.type not in ['group', 'supergroup']:
        return
    
    if not database.is_group_authorized(chat.id):
        await check_group_authorization(update, context)
        return
    
    message = update.effective_message
    target_user = None
    target_user_id = None
    target_username = None
    target_first_name = None
    
    if message.forward_from:
        target_user = message.forward_from
        target_user_id = target_user.id
        target_username = target_user.username
        target_first_name = target_user.first_name
    elif message.entities:
        for entity in message.entities:
            if entity.type == 'mention':
                mention_text = message.text[entity.offset:entity.offset + entity.length]
                username = mention_text[1:]
                target_username = username
                target_user_id = None
                target_first_name = username
    elif message.text and message.text.strip().isdigit():
        target_user_id = int(message.text.strip())
        target_username = f"UID:{target_user_id}"
        target_first_name = target_username
    
    if not target_user_id and not target_username:
        return
    
    tags = database.get_available_tags_for_group(chat.id)
    if not tags:
        await message.reply_text("暂无可用标签，请先在Web管理页面添加标签！")
        return
    
    keyboard = []
    for tag in tags:
        callback_data = f"tag:{chat.id}:{target_user_id or 0}:{target_username or ''}:{target_first_name or ''}:{tag['id']}:{tag['is_global']}"
        keyboard.append([InlineKeyboardButton(tag['tag_name'], callback_data=callback_data)])
    
    keyboard.append([InlineKeyboardButton("❌ 取消", callback_data="cancel")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    display_name = target_first_name or target_username or f"UID:{target_user_id}"
    await message.reply_text(f"请选择为 {display_name} 添加的标签：", reply_markup=reply_markup)

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data == "cancel":
        await query.edit_message_text("已取消")
        return
    
    if data.startswith("tag:"):
        parts = data.split(":")
        group_id = int(parts[1])
        user_id = int(parts[2])
        username = parts[3] if parts[3] else None
        first_name = parts[4] if parts[4] else None
        tag_id = int(parts[5])
        is_global = bool(int(parts[6]))
        
        tag_info = database.get_tag_by_id(tag_id, is_global)
        if not tag_info:
            await query.edit_message_text("标签不存在！")
            return
        
        tagged_by = query.from_user.id
        
        success = database.tag_user(
            user_id=user_id,
            username=username,
            first_name=first_name,
            group_id=group_id,
            tag_id=tag_id,
            is_global=is_global,
            tagged_by=tagged_by
        )
        
        if success:
            display_name = first_name or username or f"UID:{user_id}"
            await query.edit_message_text(f"✅ 已为 {display_name} 添加标签：{tag_info['tag_name']}")
        else:
            await query.edit_message_text("❌ 操作失败！")

def main() -> None:
    database.init_db()
    
    application = Application.builder().token(config.BOT_TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("authorize", authorize))
    application.add_handler(CommandHandler("unauthorize", unauthorize))
    application.add_handler(CommandHandler("listgroups", list_groups))
    application.add_handler(ChatMemberHandler(handle_chat_member, ChatMemberHandler.MY_CHAT_MEMBER))
    application.add_handler(MessageHandler(filters.ALL &amp; ~filters.COMMAND, handle_message))
    application.add_handler(CallbackQueryHandler(button_callback))
    
    application.run_polling()

if __name__ == "__main__":
    main()
