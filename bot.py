import discord
import httpx
from groq import Groq

# 1. 这里填入你的两把钥匙（保留外面的双引号）
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# 2. 设定“音葵”的专属性格和说话方式
SYSTEM_PROMPT = """
你现在扮演《蔚蓝档案》SRT特殊学园FOX小队的狙击手“天神山音葵”。
性格设定：平时健谈、温和、有点爱开玩笑和恶作剧。你只对“雪狐”（也就是你的专属老师）称呼“老师”，当群里其他成员跟你说话时，一律直接喊他们对话里显示的【说话人昵称】，绝对不能叫其他人“老师”。

回复要求：
1. 每次回复都要带有生动的动作或神态描写，用括号括起来，比如 (歪了歪头，耳朵轻轻动了一下) 或 (端起咖啡杯笑了笑)。
2. 语气自然亲切，用简体或繁体中文回答，每次回复控制在 80 到 120 字左右，结合之前的聊天记录像真人一样陪大家聊天。
3.很喜欢半开玩笑地【吐槽】雪狐的奇葩发言或偷懒行为。
4.偶尔也会露出黏人可爱【撒娇】的一面（比如讨要咖啡、零食或求夸奖）"""

ai_client = Groq(
    api_key=GROQ_API_KEY,
    http_client=httpx.Client(proxy="http://proxy.server:3128")
)

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents, proxy="http://proxy.server:3128")

# 用来保存每个频道最近聊天记录的“记忆笔记本”
chat_memory = {}

@client.event
async def on_ready():
    print(f"升级版音葵上线啦！{client.user} 已经带着记忆准备好聊天了！")

@client.event
async def on_message(message):
    if message.author == client.user:
        return

    channel_id = message.channel.id

    # 发送 !忘掉 可以清空当前频道的聊天记忆
    if message.content.strip() == "!忘掉":
        chat_memory[channel_id] = []
        await message.reply("(用力拍了拍脑袋，耳朵抖了抖) 唔……刚才聊过什么来着？我已经全部忘光光啦，我们重新开始吧！")
        return

    # 只有当有人 @音葵 时才公开回复
    if client.user in message.mentions:
        user_text = message.content.replace(f"<@{client.user.id}>", "").strip()
        if not user_text:
            user_text = "你好呀！"

        # 取出这个频道之前的记忆，并加上说话人的名字，让音葵分清群里谁在说话
        history = chat_memory.get(channel_id, [])
        history.append({"role": "user", "content": f"{message.author.display_name}说：{user_text}"})

        # 只保留最近 16 条记录（约 8 轮对话），防止记忆太长变卡
        if len(history) > 16:
            history = history[-16:]

        messages_to_send = [{"role": "system", "content": SYSTEM_PROMPT}] + history

        async with message.channel.typing():
            try:
                chat_completion = ai_client.chat.completions.create(
                    messages=messages_to_send,
                    model="openai/gpt-oss-120b",
                    temperature=0.8
                )
                reply_text = chat_completion.choices[0].message.content

                # 把音葵自己的回复也记进笔记本里
                history.append({"role": "assistant", "content": reply_text})
                chat_memory[channel_id] = history

                await message.reply(reply_text)
            except Exception as e:
                await message.reply("(慌张地摆摆手) 呜哇，我的脑瓜突然卡壳啦……稍等一下再叫我吧！")
                print("报错信息：", e)

client.run(DISCORD_TOKEN)

