import asyncio
import json
import os
import random
import time
from pathlib import Path

import discord
from discord.ext import commands


DATA_FILE = Path("data/users.json")
DATA_FILE.parent.mkdir(parents=True, exist_ok=True)


def load_env_file() -> None:
    env_path = Path(__file__).resolve().parent / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


SYSTEM_MESSAGES = [
    "SYSTEM NOTICE: A hidden process has started generating drama in this server.",
    "WARN: The universe is temporarily unstable. Please ignore the strange noises.",
    "ADMIN OVERRIDE: Someone has requested a chaos event. Expect unusual outcomes.",
    "SYSTEM: A new command was detected in the void. The bot is not responsible for the consequences.",
    "NOTICE: The local timeline has been slightly bent. Please continue as normal.",
]

RANDOM_EVENTS = [
    {"title": "Coin Storm", "reward": {"coins": 40, "xp": 25}, "message": "A mysterious rain of coins falls from the sky. You collect some before it disappears."},
    {"title": "XP Mirage", "reward": {"coins": 10, "xp": 50}, "message": "A glowing mirror appears and gives you a burst of experience."},
    {"title": "Quest Ping", "reward": {"coins": 35, "xp": 30}, "message": "A quest board flickers to life and rewards you for being ready."},
    {"title": "Chaos Chest", "reward": {"coins": 60, "xp": 20}, "message": "An oddly glowing chest pops out of the floor and opens on its own."},
    {"title": "Mischief Bonus", "reward": {"coins": 20, "xp": 15}, "message": "The chaos bot has a good mood today and gives you a small bonus."},
]

SHOP_ITEMS = [
    {"name": "Lucky Charm", "price": 120, "effect": "coins", "amount": 25, "description": "A charm that slightly improves your luck."},
    {"name": "XP Booster", "price": 180, "effect": "xp", "amount": 60, "description": "A temporary burst of experience for your next actions."},
    {"name": "Chaos Token", "price": 100, "effect": "special", "amount": 1, "description": "A token that unlocks an extra chaos event bonus."},
]

ACHIEVEMENTS = [
    {"id": "first_daily", "name": "Daily Starter", "description": "Claim your first daily reward."},
    {"id": "first_work", "name": "Hard Worker", "description": "Complete your first work command."},
    {"id": "first_rob", "name": "Sneaky", "description": "Successfully rob someone once."},
    {"id": "first_event", "name": "Event Hunter", "description": "Trigger your first chaos event."},
    {"id": "shop_buyer", "name": "Shopper", "description": "Buy your first item from the shop."},
]


intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)
ACTIVE_CHAOS_EVENT = None


def load_profiles() -> dict:
    if not DATA_FILE.exists():
        return {}

    try:
        with DATA_FILE.open("r", encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError:
        return {}


def save_profiles(data: dict) -> None:
    with DATA_FILE.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)


def get_profile(user: discord.User) -> dict:
    profiles = load_profiles()
    user_id = str(user.id)

    if user_id not in profiles:
        profiles[user_id] = {
            "name": user.name,
            "coins": 100,
            "xp": 0,
            "last_daily": 0,
            "last_work": 0,
            "achievement_ids": [],
            "inventory": [],
            "events_seen": 0,
            "rob_successes": 0,
        }
        save_profiles(profiles)

    profiles[user_id]["name"] = user.name
    return profiles[user_id]


def save_profile(user: discord.User, profile: dict) -> None:
    profiles = load_profiles()
    profiles[str(user.id)] = profile
    save_profiles(profiles)


def get_level(xp: int) -> int:
    return (xp // 100) + 1


def unlock_achievement(profile: dict, achievement_id: str) -> None:
    if achievement_id not in profile["achievement_ids"]:
        profile["achievement_ids"].append(achievement_id)


def achievement_embed(profile: dict) -> discord.Embed:
    embed = discord.Embed(title="🏆 Achievements", color=discord.Color.gold())
    unlocked = []

    for item in ACHIEVEMENTS:
        status = "✅" if item["id"] in profile["achievement_ids"] else "⬜"
        unlocked.append(f"{status} **{item['name']}** - {item['description']}")

    embed.description = "\n".join(unlocked)
    return embed


def add_xp_and_coins(profile: dict, coins: int = 0, xp: int = 0) -> None:
    profile["coins"] += coins
    profile["xp"] += xp


def can_claim_daily(profile: dict) -> bool:
    now = int(time.time())
    return now - profile["last_daily"] >= 86400


@bot.event
async def on_ready() -> None:
    print(f"Logged in as {bot.user.name} ({bot.user.id})")
    print("Chaos bot and Game bot are online.")


@bot.event
async def on_message(message: discord.Message) -> None:
    if message.author.bot:
        return

    if ACTIVE_CHAOS_EVENT is not None and message.channel.id == ACTIVE_CHAOS_EVENT["channel_id"]:
        if message.content.strip().lower() == "survive":
            author_id = str(message.author.id)
            if author_id not in ACTIVE_CHAOS_EVENT["participants"]:
                ACTIVE_CHAOS_EVENT["participants"].add(author_id)
                profile = get_profile(message.author)
                add_xp_and_coins(profile, coins=10, xp=20)
                save_profile(message.author, profile)
                await message.channel.send(f"✅ {message.author.mention} survived the meteor and earned 10 coins and 20 XP.")

    await bot.process_commands(message)

    if message.content.startswith("!"):
        cmd = message.content.split()[0][1:].lower()
        known_commands = {command.name for command in bot.commands}

        if cmd not in known_commands:
            if random.random() < 0.85:
                await message.channel.send(
                    f"⚠️ SYSTEM NOTICE: Unknown command `!{cmd}`. The chaos engine has detected an unregistered input."
                )

    if random.random() < 0.08 and not message.content.startswith("!"):
        await message.channel.send(f"📢 SYSTEM MESSAGE: {random.choice(SYSTEM_MESSAGES)}")


@bot.command(name="chaos")
async def chaos_command(ctx: commands.Context) -> None:
    global ACTIVE_CHAOS_EVENT

    if ACTIVE_CHAOS_EVENT is not None:
        await ctx.send("⚠️ A chaos event is already active. Type `survive` in the current channel before the timer ends.")
        return

    ACTIVE_CHAOS_EVENT = {
        "channel_id": ctx.channel.id,
        "participants": set(),
    }

    await ctx.send("🌪️ **CHAOS EVENT:** A meteor just hit the server! Everyone has 30 seconds to type `survive`")

    await asyncio.sleep(30)

    if ACTIVE_CHAOS_EVENT is not None and ACTIVE_CHAOS_EVENT["channel_id"] == ctx.channel.id:
        total_survivors = len(ACTIVE_CHAOS_EVENT["participants"])
        await ctx.send(
            f"🌪️ The meteor storm is over. {total_survivors} player(s) survived the chaos."
        )
        ACTIVE_CHAOS_EVENT = None


@bot.command(name="profile")
async def profile(ctx: commands.Context) -> None:
    profile = get_profile(ctx.author)
    level = get_level(profile["xp"])

    embed = discord.Embed(title=f"{ctx.author.display_name}'s Profile", color=discord.Color.green())
    embed.add_field(name="Level", value=str(level), inline=True)
    embed.add_field(name="XP", value=str(profile["xp"]), inline=True)
    embed.add_field(name="Coins", value=str(profile["coins"]), inline=True)
    embed.add_field(name="Achievements", value=str(len(profile["achievement_ids"])), inline=True)
    embed.add_field(name="Inventory", value=str(len(profile["inventory"])), inline=True)
    embed.set_thumbnail(url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
    await ctx.send(embed=embed)


@bot.command(name="daily")
async def daily(ctx: commands.Context) -> None:
    profile = get_profile(ctx.author)

    if not can_claim_daily(profile):
        remaining = 86400 - (int(time.time()) - profile["last_daily"])
        hours, remainder = divmod(remaining, 3600)
        minutes, _ = divmod(remainder, 60)
        await ctx.send(f"⏳ You already claimed your daily reward. Try again in {hours}h {minutes}m.")
        return

    reward_coins = random.randint(75, 150)
    reward_xp = random.randint(30, 60)
    profile["last_daily"] = int(time.time())
    add_xp_and_coins(profile, coins=reward_coins, xp=reward_xp)
    unlock_achievement(profile, "first_daily")
    save_profile(ctx.author, profile)

    await ctx.send(
        f"🎁 Daily reward claimed! You earned {reward_coins} coins and {reward_xp} XP."
    )


@bot.command(name="work")
async def work(ctx: commands.Context) -> None:
    profile = get_profile(ctx.author)
    now = int(time.time())

    if now - profile["last_work"] < 30:
        await ctx.send("⏳ You are already working hard. Wait a bit before taking another job.")
        return

    reward_coins = random.randint(20, 80)
    reward_xp = random.randint(15, 35)
    profile["last_work"] = now
    add_xp_and_coins(profile, coins=reward_coins, xp=reward_xp)
    unlock_achievement(profile, "first_work")
    save_profile(ctx.author, profile)

    await ctx.send(
        f"💼 You worked a shift and earned {reward_coins} coins and {reward_xp} XP."
    )


@bot.command(name="rob")
async def rob(ctx: commands.Context, target: discord.Member = None) -> None:
    if target is None or target == ctx.author:
        await ctx.send("⚠️ Mention a valid user to rob, for example `!rob @someone`.")
        return

    if target.bot:
        await ctx.send("🤖 You cannot rob a bot. That would be unfair, even for chaos.")
        return

    profile = get_profile(ctx.author)
    target_profile = get_profile(target)

    if random.random() < 0.10:
        stolen = random.randint(25, 120)
        if target_profile["coins"] < stolen:
            stolen = target_profile["coins"]

        target_profile["coins"] = max(0, target_profile["coins"] - stolen)
        profile["coins"] += stolen
        profile["xp"] += 35
        profile["rob_successes"] += 1
        unlock_achievement(profile, "first_rob")
        save_profile(ctx.author, profile)
        save_profile(target, target_profile)

        await ctx.send(
            f"💰 You successfully robbed {target.mention} and stole {stolen} coins."
        )
    else:
        penalty = random.randint(10, 40)
        profile["coins"] = max(0, profile["coins"] - penalty)
        profile["xp"] += 10
        save_profile(ctx.author, profile)

        await ctx.send(
            f"🚨 Your robbery failed! The guard caught you and you lost {penalty} coins."
        )


@bot.command(name="gamble")
async def gamble(ctx: commands.Context, amount: int = 0) -> None:
    profile = get_profile(ctx.author)

    if amount <= 0:
        await ctx.send("⚠️ Use `!gamble <amount>` with a positive number.")
        return

    if profile["coins"] < amount:
        await ctx.send("💸 You do not have enough coins to gamble that much.")
        return

    outcome = random.choice(["win", "lose"])

    if outcome == "win":
        winnings = amount * 2
        profile["coins"] += winnings
        profile["xp"] += 25
        await ctx.send(f"🎲 You won the gamble! You earned {winnings} coins and 25 XP.")
    else:
        profile["coins"] -= amount
        profile["xp"] += 10
        await ctx.send(f"🎲 You lost the gamble and paid {amount} coins.")

    save_profile(ctx.author, profile)


@bot.command(name="leaderboard")
async def leaderboard(ctx: commands.Context) -> None:
    profiles = load_profiles()
    sorted_profiles = sorted(
        profiles.values(),
        key=lambda item: (item.get("coins", 0), item.get("xp", 0)),
        reverse=True,
    )[:10]

    embed = discord.Embed(title="🏆 Leaderboard", color=discord.Color.orange())

    if not sorted_profiles:
        embed.description = "No users have joined the game yet."
        await ctx.send(embed=embed)
        return

    leaderboard_text = []
    for index, item in enumerate(sorted_profiles, start=1):
        leaderboard_text.append(
            f"{index}. **{item['name']}** — {item['coins']} coins, {item['xp']} XP"
        )

    embed.description = "\n".join(leaderboard_text)
    await ctx.send(embed=embed)


@bot.command(name="event")
async def event(ctx: commands.Context) -> None:
    profile = get_profile(ctx.author)
    selected = random.choice(RANDOM_EVENTS)

    profile["events_seen"] += 1
    unlock_achievement(profile, "first_event")

    reward_coins = selected["reward"].get("coins", 0)
    reward_xp = selected["reward"].get("xp", 0)
    add_xp_and_coins(profile, coins=reward_coins, xp=reward_xp)
    save_profile(ctx.author, profile)

    embed = discord.Embed(title=f"🎲 Random Event: {selected['title']}", color=discord.Color.purple())
    embed.description = selected["message"]
    embed.add_field(name="Reward", value=f"{reward_coins} coins, {reward_xp} XP", inline=False)
    await ctx.send(embed=embed)


@bot.command(name="achievement")
async def achievement(ctx: commands.Context) -> None:
    profile = get_profile(ctx.author)
    await ctx.send(embed=achievement_embed(profile))


@bot.command(name="shop")
async def shop(ctx: commands.Context) -> None:
    embed = discord.Embed(title="🛒 Shop", color=discord.Color.blue())
    for item in SHOP_ITEMS:
        embed.add_field(
            name=f"{item['name']} - {item['price']} coins",
            value=f"{item['description']}",
            inline=False,
        )

    embed.set_footer(text="Use !buy <item> to purchase an item.")
    await ctx.send(embed=embed)


@bot.command(name="buy")
async def buy(ctx: commands.Context, item_name: str) -> None:
    profile = get_profile(ctx.author)
    item = next((entry for entry in SHOP_ITEMS if entry["name"].lower() == item_name.lower()), None)

    if item is None:
        await ctx.send("⚠️ That item is not available in the shop.")
        return

    if profile["coins"] < item["price"]:
        await ctx.send("💸 You do not have enough coins to buy that item.")
        return

    profile["coins"] -= item["price"]
    profile["inventory"].append(item["name"])

    if item["effect"] == "coins":
        profile["coins"] += item["amount"]
    elif item["effect"] == "xp":
        profile["xp"] += item["amount"]
    elif item["effect"] == "special":
        profile["xp"] += 20
        profile["coins"] += 10

    unlock_achievement(profile, "shop_buyer")
    save_profile(ctx.author, profile)

    await ctx.send(f"🛍️ You bought **{item['name']}** for {item['price']} coins.")


load_env_file()
TOKEN = os.getenv("DISCORD_TOKEN")

if __name__ == "__main__":
    if not TOKEN:
        print("Missing DISCORD_TOKEN environment variable. Set it in your shell or .env file.")
    else:
        bot.run(TOKEN)
