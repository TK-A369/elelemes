import asyncio

# import aioconsole as aioc
import prompt_toolkit as ptk
import ollama

from . import tools, tui, chatbot, msg_passing, commands


async def amain():

    main_queue = asyncio.Queue()

    tui_app_queue = await tui.create_app(main_queue)

    async def print_ptk(text):
        await tui_app_queue.put(msg_passing.TuiAppPrintMsg(text))

    await print_ptk("Hello world!\n")
    await print_ptk(repr(commands.cmds_dict) + '\n')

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

    def new_chatbot():
        nonlocal chatbots
        nonlocal attached_chatbot
        cb_id = get_chatbot_id()
        cb = chatbot.ChatBot(cb_id, ollama_cl, main_queue, inference_semaphore)
        chatbots[cb_id] = cb
        attached_chatbot = cb_id
        asyncio.create_task(cb.worker_task())
    new_chatbot()

    cmd_executor = commands.CmdExecutor(main_queue, chatbots)

    new_user_msg = True
    while True:
        main_msg: msg_passing.MainMsg = await main_queue.get()
        match main_msg:
            case msg_passing.MainTextMsg(chatbot_id, text):
                if chatbot_id is None or chatbot_id == attached_chatbot:
                    await print_ptk(text)

            case msg_passing.MainAwaitInputMsg(chatbot_id):
                await print_ptk(f"(chatbot {chatbot_id} awaits input)\n")

            case msg_passing.MainInputAvailableMsg(user_msg):
                if len(user_msg) > 0 and user_msg[0] == '/':
                    await cmd_executor.exec(user_msg[1:])
                else:
                    if attached_chatbot in chatbots:
                        await chatbots[attached_chatbot].input_queue.put(user_msg)
                    else:
                        await print_ptk("You are not attached to any chatbot right now\n")

            case msg_passing.MainInterrupt():
                await print_ptk('\n' + '=' * 10 + '\n')
                await print_ptk("Interrupted!\n")
                await print_ptk('=' * 10 + '\n')

            case msg_passing.MainShutdown():
                await print_ptk("Goodbye!\n")
                break

            case msg_passing.MainAttachChatbot(chatbot_id):
                if chatbot_id is None or chatbot_id in chatbots:
                    await print_ptk('\n' + '=' * 10 + '\n')
                    if attached_chatbot is not None:
                        await print_ptk(
                            f"Detaching from chatbot {attached_chatbot}\n")
                    if chatbot_id is not None:
                        await print_ptk(
                            f"Attaching to chatbot {chatbot_id}\n")
                    attached_chatbot = chatbot_id
                    await print_ptk('=' * 10 + '\n')
                    if chatbot_id is not None:
                        await print_ptk(chatbots[chatbot_id].screen_content)
                else:
                    await print_ptk(f"Chatbot with ID {chatbot_id} doesn't exist\n")


def main():
    asyncio.run(amain())


if __name__ == '__main__':
    main()
