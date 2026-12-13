import asyncio
import datetime
import typing

import ollama

from . import tui, chatbot, msg_passing, commands, tools


async def amain():

    main_queue = asyncio.Queue()

    tui_manager = tui.TuiManager(main_queue)
    tui_app_queue = tui_manager.tui_app_queue

    main_system_chat_entries = []

    async def main_system_chat_entries_source():
        return main_system_chat_entries
    tui_manager.chat_entries_sources['main_system'] = main_system_chat_entries_source

    async def print_main_system(text):
        nonlocal main_system_chat_entries
        main_system_chat_entries.append(
            tui.ChatSystemEntry(text, datetime.datetime.now()))

    await print_main_system("Hello world!")
    tui_manager.chat_entries_dirty.set()

    next_chatbot_id = 0

    def get_chatbot_id():
        nonlocal next_chatbot_id
        res = next_chatbot_id
        next_chatbot_id += 1
        return res

    ollama_cl = ollama.AsyncClient()

    chatbots: typing.Dict[int, chatbot.ChatBot] = {}
    inference_semaphore = asyncio.Semaphore(1)
    attached_chatbot: typing.Optional[int] = None

    tool_caller = tools.ToolCaller(tui_manager.chat_entries_dirty)

    async def attach_chatbot(chatbot_id: typing.Optional[int]):
        nonlocal attached_chatbot
        if chatbot_id is None or chatbot_id in chatbots:
            msg = '=' * 10 + '\n'
            if attached_chatbot is not None:
                msg += f"Detaching from chatbot {attached_chatbot}\n"
            if chatbot_id is not None:
                msg += f"Attaching to chatbot {chatbot_id}\n"
            attached_chatbot = chatbot_id
            msg += '=' * 10
            # if chatbot_id is not None:
            #     await print_main_system(chatbots[chatbot_id].screen_content)
            await print_main_system(msg)
        else:
            await print_main_system(f"Chatbot with ID {chatbot_id} doesn't exist")
        tui_manager.attached_chatbot = chatbot_id
        tui_manager.chat_entries_dirty.set()

    async def new_chatbot():
        nonlocal chatbots
        nonlocal attached_chatbot
        cb_id = get_chatbot_id()
        cb = chatbot.ChatBot(
            cb_id,
            ollama_cl,
            main_queue,
            tui_manager.chat_entries_dirty,
            tool_caller,
            inference_semaphore)
        chatbots[cb_id] = cb
        await attach_chatbot(cb_id)
        asyncio.create_task(cb.worker_task())

        async def cb_chat_entries_source():
            return cb.chat_entries
        tui_manager.chat_entries_sources[f'cb_{cb_id}'] = cb_chat_entries_source
    await new_chatbot()

    cmd_executor = commands.CmdExecutor(
        main_queue,
        chatbots,
        tui_manager.chat_entries_dirty)
    tui_manager.chat_entries_sources['cmd_executor_system'] = \
        cmd_executor.make_cmd_system_chat_entries_source()

    new_user_msg = True
    while True:
        main_msg: msg_passing.MainMsg = await main_queue.get()
        match main_msg:
            case msg_passing.MainTextMsg(chatbot_id, text):
                # if chatbot_id is None or chatbot_id == attached_chatbot:
                #     await print_main_system(text)
                pass

            case msg_passing.MainAwaitInputMsg(chatbot_id):
                await print_main_system(f"(chatbot {chatbot_id} awaits input)")
                tui_manager.chat_entries_dirty.set()

            case msg_passing.MainInputAvailableMsg(user_msg):
                if len(user_msg) > 0 and user_msg[0] == '/':
                    await cmd_executor.exec(user_msg[1:])
                else:
                    if attached_chatbot in chatbots:
                        await chatbots[attached_chatbot].input_queue.put(user_msg)
                    else:
                        await print_main_system("You are not attached to any chatbot right now")
                        tui_manager.chat_entries_dirty.set()

            case msg_passing.MainInterrupt():
                await print_main_system('=' * 10 + "\nInterrupted!\n" + '=' * 10)
                tui_manager.chat_entries_dirty.set()

            case msg_passing.MainShutdown():
                await print_main_system("Goodbye!")
                tui_manager.chat_entries_dirty.set()
                break

            case msg_passing.MainAttachChatbot(chatbot_id):
                await attach_chatbot(chatbot_id)


def main():
    asyncio.run(amain())


if __name__ == '__main__':
    main()
