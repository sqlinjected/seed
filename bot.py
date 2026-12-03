import json
import os
from datetime import datetime

import discord
from discord import app_commands
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)


@client.event
async def on_ready():
    await tree.sync()
    print(f"logged in as {client.user}")


@tree.command(name="ping", description="check if seed is alive")
async def ping(interaction: discord.Interaction):
    ms = round(client.latency * 1000)
    await interaction.response.send_message(f"pong {ms}ms")


@tree.command(name="backup", description="save this server's roles and channels")
@app_commands.default_permissions(manage_guild=True)
@app_commands.checks.has_permissions(manage_guild=True)
async def backup(interaction: discord.Interaction):
    guild = interaction.guild
    if guild is None:
        await interaction.response.send_message("use this in a server")
        return

    data = {"name": guild.name, "roles": [], "categories": [], "channels": []}

    for role in guild.roles:
        if role.is_default() or role.managed:
            continue
        data["roles"].append({
            "name": role.name,
            "color": role.color.value,
            "hoist": role.hoist,
            "mentionable": role.mentionable,
            "position": role.position,
        })

    for cat in guild.categories:
        data["categories"].append({"name": cat.name, "position": cat.position})

    for ch in guild.channels:
        if isinstance(ch, discord.CategoryChannel):
            continue
        data["channels"].append({
            "name": ch.name,
            "type": str(ch.type),
            "category": ch.category.name if ch.category else None,
            "position": ch.position,
            "topic": getattr(ch, "topic", None),
            "slowmode": getattr(ch, "slowmode_delay", 0),
            "nsfw": getattr(ch, "nsfw", False),
        })

    os.makedirs("backups", exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    path = f"backups/{guild.id}_{stamp}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    await interaction.response.send_message(
        f"saved {len(data['roles'])} roles, {len(data['channels'])} channels",
        file=discord.File(path),
    )


@backup.error
async def backup_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("you need Manage Server to use this", ephemeral=True)
    else:
        raise error


@tree.command(name="backups", description="list this server's saved backups")
@app_commands.default_permissions(manage_guild=True)
@app_commands.checks.has_permissions(manage_guild=True)
async def backups(interaction: discord.Interaction):
    guild = interaction.guild
    if guild is None:
        await interaction.response.send_message("use this in a server")
        return

    files = []
    if os.path.isdir("backups"):
        files = sorted(f for f in os.listdir("backups") if f.startswith(str(guild.id)))

    if not files:
        await interaction.response.send_message("no backups yet, run /backup first", ephemeral=True)
        return

    await interaction.response.send_message("\n".join(files[-20:]), ephemeral=True)


@backups.error
async def backups_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("you need Manage Server to use this", ephemeral=True)
    else:
        raise error


if not TOKEN:
    print("no DISCORD_TOKEN in .env")
else:
    client.run(TOKEN)