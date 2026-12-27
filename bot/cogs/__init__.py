# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█░░░█░█░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
# ║   ░▀▀▀░▀▀▀░▀▀░░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
# ║                                                                  ║
# ║            © 2026 NYLIA Devs — All Rights Reserved              ║
# ║                                                                  ║
# ║   discord  ──  https://discord.gg/TWtY6JDnVr                      ║
# ║   youtube  ──  https://youtube.com/@NYLIADevs                   ║
# ║   github   ──  https://github.com/RayExo                        ║
# ║                                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

from __future__ import annotations
import traceback

from core import nylia
from colorama import Fore, Style, init


from .commands.help import Help
from .commands.core import Utility, Webhooks
from .commands.general import General
from .commands.music import Music
from .commands.automod import Automod
from .commands.welcome import Welcomer
from .commands.fun import Fun
from .commands.Games import Games
from .commands.extra import Extra
from .commands.owner import Owner
from .commands.voice import Voice
from .commands.afk import afk
from .commands.ignore import Ignore
from .commands.Media import Media
from .commands.Invc import Invcrole
from .commands.giveaway import Giveaway
from .commands.Embed import Embed
from .commands.steal import Steal
from .commands.timer import Timer
from .commands.blacklist import Blacklist
from .commands.block import Block
from .commands.nightmode import Nightmode
from .commands.tracking import Tracking
from .commands.owner import Badges
#from .commands.map import Map
from .commands.autoresponder import AutoResponder
from .commands.customrole import Customrole
from .commands.autorole import AutoRole
from .commands.ticket import TicketCog
from .commands.logging import Logging
from .commands.translate import TranslateCog
from .commands.jail import Jail
from .commands.nickname import Nickname
from .commands.antinuke import Antinuke
from .commands.extraown import Extraowner
from .commands.anti_wl import Whitelist
from .commands.anti_unwl import Unwhitelist
from .commands.slots import Slots
from .commands.blackjack import Blackjack
from .commands.autoreact import AutoReaction
from .commands.stats import Stats
from .commands.emergency import Emergency
from .commands.notify import NotifCommands
from .commands.status import Status
from .commands.np import NoPrefix
from .commands.filters import FilterCog
from .commands.owner2 import Global
from .commands.qr import QR
from .commands.vanityroles import VanityRoles
from .commands.reactionroles import ReactionRoles 
from .commands.messages import Messages
from .commands.fastgreet import FastGreet
from .commands.counting import Counting
from .commands.j2c import JoinToCreate
from .commands.ai import AI 
from .commands.dms import StaffDMCog
from .commands.booster import Booster
from .commands.leveling import Leveling
from .commands.stickymessage import StickyMessage
from .commands.verification import Verification
#from .commands.minecraft import Minecraft
from .commands.encryption import encryption
from .commands.calc import calculator
from .commands.joindm import joindm
from .commands.Birthday import Birthdays
from .commands.nitro import Nitro
from .commands.image import ImageCommands
from .commands.youtube import Youtube
from .commands.branding import Branding
from .commands.premium import Premium
from .commands.ship import Ship
from .commands.marry import Marry
from .commands.emojisync import EmojiSyncCmd
from .commands.profile import Profile
from .commands.starboard import Starboard
from .commands.confession import Confession
from .commands.todo import Todo
from .commands.playlist import Playlist
from .commands.extrafun import ExtraFun
from .commands.toolbox import Toolbox
from .commands.serveroverview import ServerOverview
from .commands.vcadmin import VCAdmin
from .commands.apply import Apply
from .commands.tagrole import TagRole
from .commands.extragames import ExtraGames
from .commands.dump import DumpAndTools
from .commands.securityplus import SecurityPlus
from .commands.automation_plus import AutomationPlus
from .commands.economy import Economy
from .commands.socialrp import SocialRP
#____________ Events _____________

#from .events.autoblacklist import AutoBlacklist
from .events.Errors import Errors
from .events.on_guild import Guild
from .events.autorole import Autorole2
from .events.auto import Autorole
from .events.greet2 import greet
from .events.mention import Mention
from .events.react import React
from .events.autoreact import AutoReactListener
#from .events.topgg import TopGG
from .events.ai import AIResponses 
from .events.stickymessage import StickyMessageListener

########-------HELP-------########
from .Nylia.antinuke import _antinuke
from .Nylia.extra import _extra
from .Nylia.general import _general
from .Nylia.automod import _automod 
from .Nylia.moderation import _moderation
#from .nylia.inviteTracker import _inviteTracker
from .Nylia.music import _music
from .Nylia.fun import _fun
from .Nylia.games import _games
from .Nylia.ignore import _ignore
from .Nylia.server import _server
from .Nylia.voice import _voice 
from .Nylia.welcome import _welcome 
from .Nylia.giveaway import _giveaway
from .Nylia.ticket import _ticket
#from .axon.vanityroles import Vanityroles69999
from .Nylia.logging import _logging
from .Nylia.vanity import _vanity
from .Nylia.inviteTracker import inviteTracker 
from .Nylia.counting import _Counting
from .Nylia.j2c import _J2C
from .Nylia.ai import _ai
from .Nylia.booster import __boost 
from .Nylia.leveling import _leveling
from .Nylia.sticky import _sticky
from .Nylia.verify import _verify
from .Nylia.encryption import _encrypt
#from .Nylia.mc import _mc
from .Nylia.joindm import _joindm
from .Nylia.birth import _birth
from .Nylia.nickname import _nickname

#########ANTINUKE#########

from .antinuke.anti_member_update import AntiMemberUpdate
from .antinuke.antiban import AntiBan
from .antinuke.antibotadd import AntiBotAdd
from .antinuke.antichcr import AntiChannelCreate
from .antinuke.antichdl import AntiChannelDelete
from .antinuke.antichup import AntiChannelUpdate
from .antinuke.antieveryone import AntiEveryone
from .antinuke.antiguild import AntiGuildUpdate
from .antinuke.antiIntegration import AntiIntegration
from .antinuke.antikick import AntiKick
from .antinuke.antiprune import AntiPrune
from .antinuke.antirlcr import AntiRoleCreate
from .antinuke.antirldl import AntiRoleDelete
from .antinuke.antirlup import AntiRoleUpdate
from .antinuke.antiwebhook import AntiWebhookUpdate
from .antinuke.antiwebhookcr import AntiWebhookCreate
from .antinuke.antiwebhookdl import AntiWebhookDelete

#Extra Optional Events 

#from .antinuke.antiemocr import AntiEmojiCreate
#from .antinuke.antiemodl import AntiEmojiDelete
#from .antinuke.antiemoup import AntiEmojiUpdate
#from .antinuke.antisticker import AntiSticker
#from .antinuke.antiunban import AntiUnban

############ AUTOMOD ############
from .automod.antispam import AntiSpam
from .automod.anticaps import AntiCaps
from .automod.antilink import AntiLink
from .automod.anti_invites import AntiInvite
from .automod.anti_mass_mention import AntiMassMention
from .automod.anti_emoji_spam import AntiEmojiSpam


from .moderation.ban import Ban
from .moderation.unban import Unban
from .moderation.timeout import Mute
from .moderation.unmute import Unmute
from .moderation.lock import Lock
from .moderation.unlock import Unlock
from .moderation.hide import Hide
from .moderation.unhide import Unhide
from .moderation.kick import Kick
from .moderation.warn import Warn
from .moderation.role import Role
from .moderation.message import Message
from .moderation.moderation import Moderation
from .moderation.topcheck import TopCheck
from .moderation.snipe import Snipe


from utils.config import BotName

async def setup(bot: nylia):
  # Resilient loader: one cog failing (duplicate command, missing optional
  # service, bad constructor) must never abort the whole extension --
  # previously a single failure rolled back every cog, leaving only the
  # bot-level commands from CodeX.py ("No Category", no play/help alias,
  # no slash commands). Errors/Help load first so error handling and the
  # custom help command are present even if later cogs fail.
  cog_classes = [
        Help, Utility, Webhooks, Errors, General, Music, Automod, Welcomer, Fun, Tracking, Games, Extra,
        Voice, Owner, Customrole, afk, Embed, Media, Ignore, Invcrole, Giveaway, Steal, Booster, Timer,
        Blacklist, Block, Nightmode, Badges, Antinuke, Whitelist, Unwhitelist, Extraowner, Slots, Blackjack,
        Stats, Emergency, Status, NoPrefix, FilterCog, Global, TicketCog, Logging, QR, VanityRoles,
        ReactionRoles, Messages, TranslateCog, FastGreet, Jail, Nickname, JoinToCreate, AI, StaffDMCog,
        Leveling, StickyMessage, Verification, encryption, calculator, joindm, Birthdays, Nitro,
        ImageCommands, Youtube, Branding, Premium, Ship, Marry, EmojiSyncCmd, Profile, Starboard,
        Confession, Todo, Playlist, ExtraFun, Toolbox, ServerOverview, VCAdmin, Apply, TagRole,
        ExtraGames, DumpAndTools, SecurityPlus, AutomationPlus, Economy, SocialRP,
        _antinuke, _extra, _general, _automod, _moderation, _music, _fun, _games, _ignore, _server,
        _voice, _welcome, _giveaway, _ticket, _logging, _vanity, inviteTracker, Counting, _Counting,
        _J2C, _ai, __boost, _leveling, _sticky, _verify, _encrypt, _joindm, _birth, _nickname,
        Guild, Autorole2, Autorole, greet, AutoResponder, Mention, AutoRole, React, AutoReaction,
        AutoReactListener, NotifCommands, StickyMessageListener, AIResponses,
        AntiMemberUpdate, AntiBan, AntiBotAdd, AntiChannelCreate, AntiChannelDelete, AntiChannelUpdate,
        AntiEveryone, AntiGuildUpdate, AntiIntegration, AntiKick, AntiPrune, AntiRoleCreate,
        AntiRoleDelete, AntiRoleUpdate, AntiWebhookUpdate, AntiWebhookCreate, AntiWebhookDelete,
        AntiSpam, AntiCaps, AntiInvite, AntiLink, AntiMassMention, AntiEmojiSpam,
        Ban, Unban, Mute, Unmute, Lock, Unlock, Hide, Unhide, Kick, Warn, Role, Message, Moderation,
        TopCheck, Snipe
    ]
  loaded, failed = 0, []
  seen = set()
  for cog_cls in cog_classes:
    if cog_cls in seen:
      continue
    seen.add(cog_cls)
    try:
      await bot.add_cog(cog_cls(bot))
      loaded += 1
      print(Fore.RED + Style.BRIGHT + f"Loaded cog: {cog_cls.__name__}")
    except Exception as exc:
      failed.append(cog_cls.__name__)
      print(Fore.RED + Style.BRIGHT + f"FAILED to load cog {cog_cls.__name__}: {type(exc).__name__}: {exc}")
      traceback.print_exc()
  summary = f"Loaded {loaded} cogs"
  if failed:
      summary += f"; FAILED ({len(failed)}): {', '.join(failed)}"
  print(Fore.GREEN + Style.BRIGHT + summary + f" -- {BotName} cogs processed.")
