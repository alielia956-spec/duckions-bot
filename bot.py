"""
DUCKIONS Discord Bot
🦆 For the Duck Kingdom
"""

import discord
from discord.ext import commands
import json
import os
import re
import asyncio

# ============================================================
# 🛠️ EDIT THIS SECTION - Put your token and words here
# ============================================================

DISCORD_BOT_TOKEN = os.getenv("DISCORD_TOKEN")  # Token set in Render dashboard

BAD_WORDS = [
    # Basic profanity
    "fuck", "fucker", "fucking", "fucked", "fucks",
    "shit", "shitting", "shithead", "bullshit", "holy shit",
    "ass", "asshole", "asses",
    "bitch", "bitches", "bitching",
    "dick", "dickhead",
    "piss", "pissing",
    "bastard",
    "crap",
    "damn",
    # Stronger profanity
    "cunt", "cunts",
    "cock", "cocksucker",
    "pussy", "pussies",
    "whore", "whores",
    "slut", "sluts",
    # Sexual
    "porn", "porno", "pornography",
    "blowjob", "handjob",
    "dildo",
    "masturbate", "masturbation",
    # Threats/violence
    "kill yourself", "kys", "kill urself",
    "go die",
    # Drugs
    "cocaine", "heroin", "meth", "crack", "mdma", "molly",
]

MESSAGE_THRESHOLD = 100  # Messages to become Duck Soldier

# ============================================================
# ROLE NAMES - Bot creates these automatically
# ============================================================

DUCKION_ROLE_NAME = "🦆 Duckion"
SOLDIER_ROLE_NAME = "🦆 Duck Soldier"
MUTED_ROLE_NAME = "🔇 Muted"
SUSPENDED_ROLE_NAME = "⛔ Suspended"

# ============================================================
# BOT CODE - Don't edit below unless you know what you're doing
# ============================================================

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

DATA_FILE = "duckions_data.json"

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    return {"users": {}, "strikes": {}}

def save_data(data):
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=4)

def get_strikes(user_id):
    data = load_data()
    return data["strikes"].get(str(user_id), 0)

def add_strike(user_id):
    data = load_data()
    user_id_str = str(user_id)
    data["strikes"][user_id_str] = data["strikes"].get(user_id_str, 0) + 1
    save_data(data)
    return data["strikes"][user_id_str]

def reset_strikes(user_id):
    data = load_data()
    user_id_str = str(user_id)
    if user_id_str in data["strikes"]:
        del data["strikes"][user_id_str]
    save_data(data)

def count_msg(user_id):
    data = load_data()
    uid = str(user_id)
    data["users"][uid] = data["users"].get(uid, 0) + 1
    save_data(data)
    return data["users"][uid]

def is_mod(user):
    return user.guild_permissions.administrator or user.guild_permissions.moderate_members

@bot.event
async def on_ready():
    print(f"✨ {bot.user} is online!")
    print("🦆 DUCKIONS BOT ACTIVE")
    await bot.change_presence(activity=discord.Activity(type=discord.ActivityType.watching, name="duckions 🦆"))

@bot.event
async def on_member_join(member):
    guild = member.guild
    role = discord.utils.get(guild.roles, name=DUCKION_ROLE_NAME)
    if not role:
        role = await guild.create_role(name=DUCKION_ROLE_NAME, colour=discord.Colour.from_rgb(255, 200, 100))
    await member.add_roles(role)
    for ch in guild.text_channels:
        if ch.permissions_for(guild.me).send_messages:
            embed = discord.Embed(title="🦆 Welcome!", description=f"{member.mention} is now a **Duckion**!\nTalk a lot to become a **Duck Soldier**!", colour=discord.Colour.from_rgb(255, 200, 100))
            await ch.send(embed=embed)
            break

def has_bad_word(text):
    text = text.lower()
    for word in BAD_WORDS:
        pattern = r'\b' + re.escape(word) + r'\b'
        if re.search(pattern, text):
            return True
    return False

@bot.event
async def on_message(message):
    if message.author.bot:
        return
    if has_bad_word(message.content):
        await message.delete()
        strikes = add_strike(message.author.id)
        guild = message.guild
        muted_role = discord.utils.get(guild.roles, name=MUTED_ROLE_NAME)
        if not muted_role:
            muted_role = await guild.create_role(name=MUTED_ROLE_NAME, colour=discord.Colour.greyple())
            for ch in guild.text_channels:
                await ch.set_permissions(muted_role, send_messages=False, speak=False)
        await message.author.add_roles(muted_role)
        embed = discord.Embed(title="⚠️ Warning", description=f"{message.author.mention} used bad language!\n**Strike {strikes}/3**", colour=discord.Colour.red())
        embed.add_field(name="Action", value="Muted for 5 minutes")
        if strikes >= 3:
            await message.channel.send(embed=embed)
            await suspend_user(message.author)
        else:
            await message.channel.send(embed=embed)
            await asyncio.sleep(300)
            try:
                await message.author.remove_roles(muted_role)
                m = await message.channel.send(f"✅ {message.author.mention} unmuted.")
                await asyncio.sleep(5)
                await m.delete()
            except:
                pass
        return
    msgs = count_msg(message.author.id)
    if msgs == MESSAGE_THRESHOLD:
        guild = message.guild
        soldier = discord.utils.get(guild.roles, name=SOLDIER_ROLE_NAME)
        if not soldier:
            soldier = await guild.create_role(name=SOLDIER_ROLE_NAME, colour=discord.Colour.from_rgb(200, 100, 50))
        duckion = discord.utils.get(guild.roles, name=DUCKION_ROLE_NAME)
        if duckion:
            await message.author.remove_roles(duckion)
        await message.author.add_roles(soldier)
        embed = discord.Embed(title="⚔️ PROMOTION!", description=f"{message.author.mention} is now a **Duck Soldier**!", colour=discord.Colour.from_rgb(200, 100, 50))
        await message.channel.send(embed=embed)
    await bot.process_commands(message)

async def suspend_user(user):
    guild = user.guild
    role = discord.utils.get(guild.roles, name=SUSPENDED_ROLE_NAME)
    if not role:
        role = await guild.create_role(name=SUSPENDED_ROLE_NAME, colour=discord.Colour.dark_red())
        for ch in guild.text_channels:
            await ch.set_permissions(role, send_messages=False, read_messages=False, view_channel=False)
    for r in [discord.utils.get(guild.roles, name=n) for n in [DUCKION_ROLE_NAME, SOLDIER_ROLE_NAME, MUTED_ROLE_NAME]]:
        if r:
            await user.remove_roles(r)
    await user.add_roles(role)

@bot.command()
async def kick(ctx, member: discord.Member, *, reason="No reason"):
    if not is_mod(ctx.author):
        return await ctx.send(embed=discord.Embed(title="❌ No permission", colour=discord.Colour.red()))
    await member.kick(reason=reason)
    await ctx.send(embed=discord.Embed(title="👢 Kicked", description=f"{member.mention}\nReason: {reason}", colour=discord.Colour.red()))

@bot.command()
async def ban(ctx, member: discord.Member, *, reason="No reason"):
    if not is_mod(ctx.author):
        return await ctx.send(embed=discord.Embed(title="❌ No permission", colour=discord.Colour.red()))
    await member.ban(reason=reason)
    await ctx.send(embed=discord.Embed(title="🔨 Banned", description=f"{member.mention}\nReason: {reason}", colour=discord.Colour.dark_red()))

@bot.command()
async def mute(ctx, member: discord.Member, *, reason="No reason"):
    if not is_mod(ctx.author):
        return await ctx.send(embed=discord.Embed(title="❌ No permission", colour=discord.Colour.red()))
    guild = ctx.guild
    role = discord.utils.get(guild.roles, name=MUTED_ROLE_NAME)
    if not role:
        role = await guild.create_role(name=MUTED_ROLE_NAME, colour=discord.Colour.greyple())
        for ch in guild.text_channels:
            await ch.set_permissions(role, send_messages=False, speak=False)
    await member.add_roles(role)
    await ctx.send(embed=discord.Embed(title="🔇 Muted", description=f"{member.mention}\nReason: {reason}", colour=discord.Colour.greyple()))

@bot.command()
async def unmute(ctx, member: discord.Member):
    if not is_mod(ctx.author):
        return await ctx.send(embed=discord.Embed(title="❌ No permission", colour=discord.Colour.red()))
    role = discord.utils.get(ctx.guild.roles, name=MUTED_ROLE_NAME)
    if role:
        await member.remove_roles(role)
    await ctx.send(embed=discord.Embed(title="✅ Unmuted", description=str(member.mention), colour=discord.Colour.green()))

@bot.command()
async def warn(ctx, member: discord.Member, *, reason="No reason"):
    if not is_mod(ctx.author):
        return await ctx.send(embed=discord.Embed(title="❌ No permission", colour=discord.Colour.red()))
    await ctx.send(embed=discord.Embed(title="⚠️ Warning", description=f"{member.mention}\nReason: {reason}", colour=discord.Colour.orange()))

@bot.command()
async def strike(ctx, member: discord.Member, *, reason="Bad behavior"):
    if not is_mod(ctx.author):
        return await ctx.send(embed=discord.Embed(title="❌ No permission", colour=discord.Colour.red()))
    s = add_strike(member.id)
    embed = discord.Embed(title="⚡ Strike", description=f"{member.mention}\nReason: {reason}\n**{s}/3 strikes**", colour=discord.Colour.orange())
    if s >= 3:
        embed.title = "🔒 Suspended"
        embed.colour = discord.Colour.red()
        await suspend_user(member)
    await ctx.send(embed=embed)

@bot.command()
async def strikes(ctx, member: discord.Member = None):
    if member is None:
        member = ctx.author
    s = get_strikes(member.id)
    await ctx.send(embed=discord.Embed(title="📊 Strikes", description=f"{member.mention}\n**{s}/3**", colour=discord.Colour.blue()))

@bot.command()
async def clearstrikes(ctx, member: discord.Member):
    if not is_mod(ctx.author):
        return await ctx.send(embed=discord.Embed(title="❌ No permission", colour=discord.Colour.red()))
    reset_strikes(member.id)
    await ctx.send(embed=discord.Embed(title="✅ Strikes Cleared", description=str(member.mention), colour=discord.Colour.green()))

@bot.command()
async def suspend(ctx, member: discord.Member, *, reason="Violation"):
    if not is_mod(ctx.author):
        return await ctx.send(embed=discord.Embed(title="❌ No permission", colour=discord.Colour.red()))
    await suspend_user(member)
    await ctx.send(embed=discord.Embed(title="🔒 Suspended", description=f"{member.mention}\nReason: {reason}", colour=discord.Colour.red()))

@bot.command()
async def unsuspend(ctx, member: discord.Member):
    if not is_mod(ctx.author):
        return await ctx.send(embed=discord.Embed(title="❌ No permission", colour=discord.Colour.red()))
    role = discord.utils.get(ctx.guild.roles, name=SUSPENDED_ROLE_NAME)
    if role:
        await member.remove_roles(role)
    duckion = discord.utils.get(ctx.guild.roles, name=DUCKION_ROLE_NAME)
    if duckion:
        await member.add_roles(duckion)
    reset_strikes(member.id)
    await ctx.send(embed=discord.Embed(title="✅ Unsuspended", description=str(member.mention), colour=discord.Colour.green()))

@bot.command()
async def purge(ctx, amount: int = 10):
    if not is_mod(ctx.author):
        return await ctx.send(embed=discord.Embed(title="❌ No permission", colour=discord.Colour.red()))
    await ctx.channel.purge(limit=amount)
    m = await ctx.send(f"✅ Deleted {amount} messages")
    await asyncio.sleep(3)
    await m.delete()

@bot.command()
async def help(ctx):
    embed = discord.Embed(title="🦆 DUCKIONS Commands", colour=discord.Colour.from_rgb(255, 200, 100))
    embed.add_field(name="👑 User", value="`.strikes` - Your strikes", inline=False)
    embed.add_field(name="🔨 Mod", value="`!kick @user` `!ban @user` `!mute @user` `!unmute @user`\n`!warn @user` `!strike @user` `!clearstrikes @user`\n`!suspend @user` `!unsuspend @user` `!purge 10`", inline=False)
    embed.add_field(name="🎯 Ranks", value="🦆 Duckion = Join\n⚔️ Duck Soldier = 100 msgs\n👑 Duck King = Owner", inline=False)
    embed.add_field(name="⚠️ Strikes", value="1 = Mute 5min\n3 = Suspended", inline=False)
    await ctx.send(embed=embed)

# ============================================================
# 🚀 RUN THE BOT
# ============================================================

if __name__ == "__main__":
    if not DISCORD_BOT_TOKEN:
        print("❌ DISCORD_TOKEN environment variable not set!")
        print("❌ Set it in Render dashboard under Environment Variables")
    else:
        bot.run(DISCORD_BOT_TOKEN)
