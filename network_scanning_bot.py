import asyncio
import logging
import sys
from os import getenv
import subprocess
from aiogram import Bot, Dispatcher, html
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import Message
from aiogram.filters import CommandObject
from aiogram.filters import Command
import openai
from openai import OpenAI
import os
import signal
import time

TOKEN = getenv("BOT_TOKEN")
client = OpenAI()
dp = Dispatcher()

@dp.message(CommandStart())
async def command_start_handler(message: Message) -> None:
    await message.answer(f"Hello, {html.bold(message.from_user.full_name)}!")

async def gpt_full(nmap,zap):
    with open("result.xml", "r", encoding="utf-8") as file:
        zap = file.read()
 
        messages = [
        {"role": "system", "content": "Виступаючи в ролі спеціаліста в сфері кібербезпеки з стажем більше 20 років ти маєш надати детальний аналіз після порівння отриманих даних та навести поради щодо вдосконалення безпеки."},
        {"role": "user", "content": f"Nmap:{nmap}\nZAP:{zap}"}]
 
        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages)
        return completion.choices[0].message.content
async def gpt(result):
    messages = [{"role": "system", "content": "Виступаючи в ролі спеціаліста в сфері кібербезпеки з стажем більше 20 років ти маєш надати детальний аналіз отриманих даних та навести поради щодо вдосконалення безпеки."},
    {"role": "user", "content": f"{result}"} ]

    completion = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages )
    return completion.choices[0].message.content

@dp.message(Command(commands=["nmap"]))
async def nmap_handler(message: Message, command: CommandObject) -> None:
    ip = command.args.strip() if command.args else None
    result = subprocess.run(["nmap", ip], capture_output=True, text=True)
    if result.returncode == 0:
        report = await gpt(result.stdout)
        await message.answer(f"{report}")
    else:
        await message.answer(f"Помилка під час виконання Nmap: {result.stderr}")

@dp.message(Command(commands=["zap"]))
async def zap_handler(message: Message, command: CommandObject) -> None:
    ip = command.args.strip() if command.args else None
    result = subprocess.Popen(["zap.sh", "-daemon", "-quickurl", "http://"+ip+"/", "-quickout","/home/dregrim/result.xml"])
    time.sleep(30)
    os.kill(result.pid, signal.SIGINT)
    await message.answer(f"<b>Результати ZAP для {ip} збережено та передано на обробку</b>", parse_mode="HTML")
    with open("result.xml", "r", encoding="utf-8") as file:
        zap = file.read()
    report = await gpt(zap)
    await message.answer(f"{report}")

@dp.message(Command(commands=["full"]))
async def full_handler(message: Message, command: CommandObject) -> None:
    ip = command.args.strip() if command.args else None
    nmap = subprocess.run(["nmap", ip], capture_output=True, text=True)
    zap_process = subprocess.Popen(["zap.sh", "-daemon", "-quickurl", "http://"+ip+"/", "-quickout","/home/dregrim/result.xml"])
    time.sleep(30)
    os.kill(zap_process.pid, signal.SIGINT)
    with open("result.xml", "r", encoding="utf-8") as file:
        zap = file.read()
    report = await gpt_full(nmap, zap)
    await message.answer(f"{report}")

async def main() -> None:
    bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    await dp.start_polling(bot)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    asyncio.run(main())