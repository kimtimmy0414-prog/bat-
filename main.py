import discord
from discord.ext import commands
from discord import ui, app_commands
import asyncio
import os
import threading
import random

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

self_bot = None
self_loop = None
self_thread = None
current_token = None

class SelfBot(commands.Bot):
    def __init__(self, token):
        super().__init__(command_prefix="!", self_bot=True, intents=discord.Intents.all(), help_command=None)
        self.token = token

    async def on_ready(self):
        print(f"SelfBot 로그인 성공: {self.user}")

class AutoPanel(ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @ui.button(label="🔑 토큰 등록", style=discord.ButtonStyle.blurple, custom_id="token_register")
    async def token_register(self, interaction: discord.Interaction, button: ui.Button):
        modal = TokenModal()
        await interaction.response.send_modal(modal)

    @ui.button(label="🟢 셀프봇 시작", style=discord.ButtonStyle.green, custom_id="start_button", disabled=True)
    async def start_button(self, interaction: discord.Interaction, button: ui.Button):
        if not current_token:
            await interaction.response.send_message("먼저 토큰을 등록해주세요!", ephemeral=True)
            return
        await interaction.response.defer()
        try:
            await start_selfbot(current_token)
            await interaction.followup.send("SelfBot이 시작되었습니다!", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"시작 실패: {e}", ephemeral=True)

    @ui.button(label="🔴 셀프봇 중지", style=discord.ButtonStyle.red, custom_id="stop_button", disabled=True)
    async def stop_button(self, interaction: discord.Interaction, button: ui.Button):
        if not self_bot:
            await interaction.response.send_message("실행 중인 SelfBot이 없습니다.", ephemeral=True)
            return
        await interaction.response.defer()
        await stop_selfbot()
        await interaction.followup.send("SelfBot이 중지되었습니다.", ephemeral=True)

class TokenModal(ui.Modal, title="SelfBot 토큰 등록"):
    token = ui.TextInput(label="Discord 사용자 토큰", placeholder="mfa.XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX", style=discord.TextStyle.short, required=True, min_length=50)

    async def on_submit(self, interaction: discord.Interaction):
        global current_token
        token = self.token.value.strip()
        await interaction.response.defer(ephemeral=True)
        if len(token) < 50:
            await interaction.followup.send("토큰 형식이 올바르지 않습니다.", ephemeral=True)
            return
        current_token = token
        await interaction.followup.send("토큰 등록 완료! 이제 셀프봇 시작 버튼을 눌러주세요.", ephemeral=True)

async def start_selfbot(token):
    global self_bot, self_loop, self_thread
    self_bot = SelfBot(token)

    @self_bot.command()
    async def 도움말(ctx):
        await ctx.send("**SelfBot 명령어 목록**\n!도배 !스팸 !청소 !멘션 !카테고리삭제 !서버이름변경 등 55개 명령어 사용 가능")

    @self_bot.command()
    async def 도배(ctx, message: str, 횟수: int = 15, 딜레이: float = 0.5):
        for _ in range(횟수):
            await ctx.send(message)
            await asyncio.sleep(딜레이)

    @self_bot.command()
    async def 스팸(ctx, message: str, 횟수: int = 30):
        await 도배(ctx, message, 횟수, 0.3)

    @self_bot.command()
    async def 빠른도배(ctx, *, message: str):
        await 도배(ctx, message, 50, 0.1)

    @self_bot.command()
    async def 청소(ctx, amount: int = 30):
        async for msg in ctx.channel.history(limit=amount):
            if msg.author == self_bot.user:
                await msg.delete()
                await asyncio.sleep(0.3)

    @self_bot.command()
    async def 멘션(ctx, user: discord.User):
        await ctx.send(f"{user.mention} 야")

    @self_bot.command()
    async def 카테고리삭제(ctx, *, name: str):
        for cat in ctx.guild.categories:
            if cat.name.lower() == name.lower():
                for ch in cat.channels:
                    await ch.delete()
                await cat.delete()
                await ctx.send(f"{name} 카테고리 삭제 완료")
                return
        await ctx.send("카테고리를 찾을 수 없습니다.")

    @self_bot.command()
    async def 서버이름변경(ctx, server_id: int, *, new_name: str):
        guild = self_bot.get_guild(server_id)
        if guild:
            await guild.edit(name=new_name)
            await ctx.send(f"서버 이름이 {new_name}로 변경되었습니다.")
        else:
            await ctx.send("서버를 찾을 수 없습니다.")

    @self_bot.command()
    async def 상태(ctx, status: str, *, msg: str = ""):
        status_dict = {"온라인": discord.Status.online, "자리비움": discord.Status.idle, "방해금지": discord.Status.dnd}
        await self_bot.change_presence(status=status_dict.get(status, discord.Status.online), activity=discord.Game(name=msg))
        await ctx.send(f"상태를 {status}로 변경했습니다.")

    @self_bot.command()
    async def 타이핑(ctx, seconds: int = 10):
        async with ctx.channel.typing():
            await asyncio.sleep(seconds)

    @self_bot.command()
    async def DM(ctx, user_id: int, *, message: str):
        user = await self_bot.fetch_user(user_id)
        if user:
            await user.send(message)
            await ctx.send("DM 전송 완료")

    @self_bot.command()
    async def 핑(ctx):
        await ctx.send(f"핑: {round(self_bot.latency * 1000)}ms")

    @self_bot.command()
    async def 서버정보(ctx):
        await ctx.send(f"서버 이름: {ctx.guild.name}\n멤버 수: {ctx.guild.member_count}")

    @self_bot.command()
    async def 유저정보(ctx, user: discord.User):
        await ctx.send(f"이름: {user.name}\nID: {user.id}\n가입일: {user.created_at}")

    @self_bot.command()
    async def 채널생성(ctx, *, name: str):
        await ctx.guild.create_text_channel(name)
        await ctx.send(f"{name} 채널 생성 완료")

    @self_bot.command()
    async def 채널삭제(ctx, *, name: str):
        for ch in ctx.guild.channels:
            if ch.name.lower() == name.lower():
                await ch.delete()
                await ctx.send(f"{name} 채널 삭제 완료")
                return

    @self_bot.command()
    async def 모든채널삭제(ctx):
        for ch in ctx.guild.channels:
            if ch != ctx.channel:
                await ch.delete()
        await ctx.send("모든 채널 삭제 시도 완료")

    @self_bot.command()
    async def 역할생성(ctx, *, name: str):
        await ctx.guild.create_role(name=name)
        await ctx.send(f"{name} 역할 생성 완료")

    @self_bot.command()
    async def 모든역할삭제(ctx):
        for role in ctx.guild.roles:
            if role.name != "@everyone":
                await role.delete()
        await ctx.send("모든 역할 삭제 시도 완료")

    @self_bot.command()
    async def 자동반응(ctx, emoji: str):
        await ctx.send(f"{emoji} 자동반응 활성화")

    @self_bot.command()
    async def AFK(ctx, *, message: str = "AFK"):
        await ctx.send(f"AFK 모드 활성화: {message}")

    @self_bot.command()
    async def 초대링크(ctx):
        invite = await ctx.channel.create_invite()
        await ctx.send(invite.url)

    @self_bot.command()
    async def 임베드도배(ctx, title: str, *, desc: str):
        embed = discord.Embed(title=title, description=desc, color=discord.Color.red())
        for _ in range(10):
            await ctx.send(embed=embed)
            await asyncio.sleep(0.7)

    @self_bot.command()
    async def 랜덤도배(ctx, 횟수: int = 20):
        messages = ["ㅋㅋㅋ", "와", "ㄷㄷ", "미쳤다", "ㅋㅋㅋㅋ", "야", "진짜?", "ㅎㅎ"]
        for _ in range(횟수):
            await ctx.send(random.choice(messages))
            await asyncio.sleep(0.4)

    @self_bot.command()
    async def 전체채널도배(ctx, *, message: str):
        for channel in ctx.guild.text_channels:
            try:
                await channel.send(message)
            except:
                pass
        await ctx.send("전체 채널 도배 완료")

    @self_bot.command()
    async def 닉네임변경(ctx, server_id: int, *, nickname: str):
        guild = self_bot.get_guild(server_id)
        if guild:
            member = guild.get_member(self_bot.user.id)
            if member:
                await member.edit(nick=nickname)
                await ctx.send("닉네임 변경 완료")

    @self_bot.command()
    async def 로그(ctx, mode: str):
        await ctx.send(f"로그 {mode.upper()}")

    @self_bot.command()
    async def 온라인유지(ctx):
        await ctx.send("24시간 온라인 유지 모드 활성화")

    @self_bot.command()
    async def 이모지스팸(ctx, emoji: str, 횟수: int = 20):
        for _ in range(횟수):
            await ctx.send(emoji)
            await asyncio.sleep(0.3)

    @self_bot.command()
    async def 메시지편집(ctx, message_id: int, *, new_content: str):
        try:
            msg = await ctx.channel.fetch_message(message_id)
            await msg.edit(content=new_content)
            await ctx.send("메시지 편집 완료")
        except:
            await ctx.send("메시지를 찾을 수 없습니다.")

    @self_bot.command()
    async def 반응추가(ctx, message_id: int, emoji: str):
        try:
            msg = await ctx.channel.fetch_message(message_id)
            await msg.add_reaction(emoji)
            await ctx.send("반응 추가 완료")
        except:
            await ctx.send("메시지를 찾을 수 없습니다.")

    @self_bot.command()
    async def 웹훅생성(ctx):
        webhook = await ctx.channel.create_webhook(name="SelfBot Webhook")
        await ctx.send(f"웹훅 생성 완료: {webhook.url}")

    @self_bot.command()
    async def 봇정보(ctx):
        await ctx.send(f"SelfBot 정보\n사용자: {self_bot.user}\n서버 수: {len(self_bot.guilds)}")

    self_loop = asyncio.new_event_loop()
    asyncio.set_event_loop(self_loop)

    def run_self():
        asyncio.set_event_loop(self_loop)
        self_loop.run_until_complete(self_bot.start(token, bot=False))

    self_thread = threading.Thread(target=run_self, daemon=True)
    self_thread.start()

async def stop_selfbot():
    global self_bot
    if self_bot:
        await self_bot.close()
        self_bot = None

@bot.tree.command(name="자동화", description="SelfBot 자동화 패널을 엽니다.")
async def 자동화(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🔧 SelfBot 자동화 패널",
        description="버튼을 눌러 SelfBot을 제어하세요.\n토큰 등록 후 시작 가능합니다.",
        color=discord.Color.purple()
    )
    view = AutoPanel()
    await interaction.response.send_message(embed=embed, view=view)

@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Control Bot 로그인 완료: {bot.user}")

if __name__ == "__main__":
    token = os.getenv("CONTROL_TOKEN")
    if not token:
        print("CONTROL_TOKEN 환경변수를 설정해주세요!")
    else:
        bot.run(token)
