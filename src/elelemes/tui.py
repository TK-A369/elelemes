import asyncio

import prompt_toolkit as ptk


async def read_input_task(
        input_queue: asyncio.Queue,
        input_evt: asyncio.Event,
        prompt_session: ptk.PromptSession):
    while True:
        await input_evt.wait()
        input_evt.clear()
        with ptk.patch_stdout.patch_stdout():
            msg = await prompt_session.prompt_async("> ")
        await input_queue.put(msg)
