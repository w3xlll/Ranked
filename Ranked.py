import discord
from discord import app_commands
from discord.ext import commands
import json, datetime

TOKEN = ""
DATA_FILE = "activity_data.json"

ALLOWED_CHANNELS = {}

RUSSIAN_CHANNELS = {}
ENGLISH_CHANNEL = 

LEVELS = [
    ("Бродяга", 5),
    ("Забытый страж", 100),
    ("Воин", 250),
    ("Авантюрист", 400),
    ("Почетный рыцарь", 700),
    ("Паладин", 1050),
    ("Мастер меча", 1450),
    ("Королевский стражник", 1900),
    ("Непревзайденный мечник", 2300),
    ("Король клинка", 2900)
]

LEVEL_ROLES = {}

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

def load_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {"all": {}, "monthly": {}, "weekly": {}, "levels": {}}

def save_data(d):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=4)

data = load_data()

def add_point(user_id: int):
    for key in ["all", "monthly", "weekly"]:
        data[key][str(user_id)] = data[key].get(str(user_id), 0) + 1
    save_data(data)

def get_level(points: int):
    name, req = LEVELS[0]
    for n, r in LEVELS:
        if points >= r:
            name, req = n, r
        else:
            break
    return name, req

@bot.event
async def on_message(msg: discord.Message):
    if msg.author.bot:
        return
    if len(msg.content.strip()) < 8:
        return
    if msg.channel.id not in ALLOWED_CHANNELS:
        return

    add_point(msg.author.id)
    total = data["all"].get(str(msg.author.id), 0)
    level_name, req = get_level(total)

    current_level = 0
    for i, (_, r) in enumerate(LEVELS, start=1):
        if total >= r:
            current_level = i
        else:
            break

    last_level = data.get("levels", {}).get(str(msg.author.id), 0)
    if current_level > last_level:
        data["levels"][str(msg.author.id)] = current_level
        save_data(data)

        is_russian = msg.channel.id in RUSSIAN_CHANNELS
        
        if is_russian:
            level_up_embed = discord.Embed(
                description=f"🎉 Поздравляем {msg.author.mention}! Ты достиг **{current_level} уровня** и стал **{level_name}**! 🏆",
                color=discord.Color.gold()
            )
        else:
            level_up_embed = discord.Embed(
                description=f"🎉 Congratulations {msg.author.mention}! You reached **level {current_level}** and became **{level_name}**! 🏆",
                color=discord.Color.gold()
            )

        await msg.channel.send(embed=level_up_embed)

        role_id = LEVEL_ROLES.get(current_level)
        if role_id:
            role = msg.guild.get_role(role_id)
            if role:
                try:
                    for rid in LEVEL_ROLES.values():
                        r = msg.guild.get_role(rid)
                        if r and r in msg.author.roles and r != role:
                            await msg.author.remove_roles(r)
                    await msg.author.add_roles(role)

                    if is_russian:
                        role_embed = discord.Embed(
                            description=f"✨ {msg.author.mention} получил роль {role.mention}!",
                            color=discord.Color.green()
                        )
                    else:
                        role_embed = discord.Embed(
                            description=f"✨ {msg.author.mention} received the {role.mention} role!",
                            color=discord.Color.green()
                        )
                    
                    await msg.channel.send(embed=role_embed)
                    
                except discord.Forbidden:
                    if is_russian:
                        error_embed = discord.Embed(
                            description="❌ У бота нет прав для выдачи ролей.",
                            color=discord.Color.red()
                        )
                    else:
                        error_embed = discord.Embed(
                            description="❌ Bot doesn't have permission to assign roles.",
                            color=discord.Color.red()
                        )
                    await msg.channel.send(embed=error_embed)
                except Exception as e:
                    print(f"Ошибка при выдаче роли: {e}")

    await bot.process_commands(msg)

@bot.tree.command(name="моястата", description="Показать свою статистику и уровень")
async def my_stats(interaction: discord.Interaction):
    if interaction.channel_id not in ALLOWED_CHANNELS:
        if interaction.channel.id in RUSSIAN_CHANNELS:
            error_embed = discord.Embed(
                description="❌ Эта команда работает только в определенных каналах.",
                color=discord.Color.red()
            )
            return await interaction.response.send_message(embed=error_embed, ephemeral=True)
        else:
            error_embed = discord.Embed(
                description="❌ This command only works in specific channels.",
                color=discord.Color.red()
            )
            return await interaction.response.send_message(embed=error_embed, ephemeral=True)
    
    uid = str(interaction.user.id)
    total = data["all"].get(uid, 0)
    month = data["monthly"].get(uid, 0)
    week = data["weekly"].get(uid, 0)
    level, req = get_level(total)
    
    is_russian = interaction.channel_id in RUSSIAN_CHANNELS
    
    if is_russian:
        embed = discord.Embed(
            title=f"📊 Статистика {interaction.user.display_name}",
            color=discord.Color.blue()
        )
        embed.add_field(name="За всё время", value=f"{total} очков", inline=False)
        embed.add_field(name="За месяц", value=f"{month} очков", inline=True)
        embed.add_field(name="За неделю", value=f"{week} очков", inline=True)
        embed.add_field(name="Уровень", value=level, inline=False)
    else:
        embed = discord.Embed(
            title=f"📊 Statistics for {interaction.user.display_name}",
            color=discord.Color.blue()
        )
        embed.add_field(name="All time", value=f"{total} points", inline=False)
        embed.add_field(name="Monthly", value=f"{month} points", inline=True)
        embed.add_field(name="Weekly", value=f"{week} points", inline=True)
        embed.add_field(name="Level", value=level, inline=False)
    
    await interaction.response.send_message(embed=embed)

def make_top_embed(period: str, is_russian: bool):
    scores = data.get(period, {})
    top = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:10]
    
    if is_russian:
        period_names = {"all": "всё время", "monthly": "месяц", "weekly": "неделю"}
        emb = discord.Embed(title=f"🏆 Топ-10 за {period_names.get(period, period)}", color=discord.Color.gold())
        if not top:
            emb.description = "Нет данных"
            return emb
        lines = []
        for i, (uid, pts) in enumerate(top, 1):
            lines.append(f"**{i}.** <@{uid}> — {pts} очков")
    else:
        period_names = {"all": "all time", "monthly": "month", "weekly": "week"}
        emb = discord.Embed(title=f"🏆 Top-10 for {period_names.get(period, period)}", color=discord.Color.gold())
        if not top:
            emb.description = "No data"
            return emb
        lines = []
        for i, (uid, pts) in enumerate(top, 1):
            lines.append(f"**{i}.** <@{uid}> — {pts} points")
    
    emb.description = "\n".join(lines)
    return emb

@bot.tree.command(name="топ", description="Показать топ-10 активных участников")
@app_commands.describe(период="all / monthly / weekly")
async def top(interaction: discord.Interaction, период: str):
    if interaction.channel_id not in ALLOWED_CHANNELS:
        if interaction.channel.id in RUSSIAN_CHANNELS:
            error_embed = discord.Embed(
                description="❌ Эта команда работает только в определенных каналах.",
                color=discord.Color.red()
            )
            return await interaction.response.send_message(embed=error_embed, ephemeral=True)
        else:
            error_embed = discord.Embed(
                description="❌ This command only works in specific channels.",
                color=discord.Color.red()
            )
            return await interaction.response.send_message(embed=error_embed, ephemeral=True)
    
    if период not in ["all", "monthly", "weekly"]:
        if interaction.channel.id in RUSSIAN_CHANNELS:
            error_embed = discord.Embed(
                description="❌ Используй: all / monthly / weekly",
                color=discord.Color.red()
            )
            return await interaction.response.send_message(embed=error_embed)
        else:
            error_embed = discord.Embed(
                description="❌ Use: all / monthly / weekly",
                color=discord.Color.red()
            )
            return await interaction.response.send_message(embed=error_embed)
    
    is_russian = interaction.channel_id in RUSSIAN_CHANNELS
    embed = make_top_embed(период, is_russian)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="сбросстаты", description="Сбросить статистику (только для определённой роли)")
async def reset_stats(interaction: discord.Interaction):
    if interaction.channel_id not in ALLOWED_CHANNELS:
        if interaction.channel.id in RUSSIAN_CHANNELS:
            error_embed = discord.Embed(
                description="❌ Эта команда работает только в определенных каналах.",
                color=discord.Color.red()
            )
            return await interaction.response.send_message(embed=error_embed, ephemeral=True)
        else:
            error_embed = discord.Embed(
                description="❌ This command only works in specific channels.",
                color=discord.Color.red()
            )
            return await interaction.response.send_message(embed=error_embed, ephemeral=True)
    
    role_id = 873546851809394688
    allowed_role = discord.utils.get(interaction.user.roles, id=role_id)
    if not allowed_role:
        if interaction.channel.id in RUSSIAN_CHANNELS:
            error_embed = discord.Embed(
                description="❌ У вас нет прав для использования этой команды.",
                color=discord.Color.red()
            )
            return await interaction.response.send_message(embed=error_embed, ephemeral=True)
        else:
            error_embed = discord.Embed(
                description="❌ You don't have permission to use this command.",
                color=discord.Color.red()
            )
            return await interaction.response.send_message(embed=error_embed, ephemeral=True)

    for key in ["all", "monthly", "weekly", "levels"]:
        data[key] = {}
    save_data(data)

    removed_count = 0
    for member in interaction.guild.members:
        for rid in LEVEL_ROLES.values():
            role = interaction.guild.get_role(rid)
            if role and role in member.roles:
                try:
                    await member.remove_roles(role)
                    removed_count += 1
                except discord.Forbidden:
                    print(f"Нет прав удалить роль у {member}")
                except Exception as e:
                    print(f"Ошибка при удалении роли: {e}")

    is_russian = interaction.channel_id in RUSSIAN_CHANNELS
    if is_russian:
        embed = discord.Embed(
            description=f"✅ Статистика успешно сброшена.\nУдалено ролей: **{removed_count}**.",
            color=discord.Color.green()
        )
    else:
        embed = discord.Embed(
            description=f"✅ Statistics successfully reset.\nRemoved roles: **{removed_count}**.",
            color=discord.Color.green()
        )
    await interaction.response.send_message(embed=embed)

@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Бот {bot.user} запущен и синхронизирован.")

bot.run(TOKEN)