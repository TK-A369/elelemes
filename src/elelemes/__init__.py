import asyncio

# import aioconsole as aioc
import prompt_toolkit as ptk
import ollama

from . import tools, tui, chatbot, msg_passing


async def amain():

    # input_queue = asyncio.Queue()
    # input_evt = asyncio.Event()
    main_queue = asyncio.Queue()
    # ptk_keybindings = ptk.key_binding.KeyBindings()
    # prompt_session = ptk.PromptSession(key_bindings=ptk_keybindings)
    # asyncio.create_task(tui.read_input_task(
    #     input_queue, input_evt, prompt_session))

    tui_app_queue = await tui.create_app(main_queue)

    async def print_ptk(text):
        await tui_app_queue.put(msg_passing.TuiAppPrintMsg(text))

    await print_ptk("Hello world!")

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

    # @ptk_keybindings.add('c-d')
    # def keyboard_interrupt_handler(event):
    #     tui_queue.put_nowait(msg_passing.TuiInterrupt())

    new_user_msg = True
    while True:
        main_msg: msg_passing.MainMsg = await main_queue.get()
        match main_msg:
            case msg_passing.MainTextMsg(chatbot_id, text):
                if chatbot_id == attached_chatbot:
                    await print_ptk(text)
            case msg_passing.MainAwaitInputMsg(chatbot_id):
                await print_ptk(f"(chatbot {chatbot_id} awaits input)\n")
            case msg_passing.MainInputAvailableMsg(user_msg):
                if len(user_msg) > 0 and user_msg[0] == '/':
                    match user_msg[1:]:
                        case 'help' | '?':
                            await print_ptk(
                                "Available commands: TODO\n")
                        case 'exit':
                            await print_ptk("Goodbye!\n")
                            should_quit = True
                            break
                        case 'detach':
                            await print_ptk('=' * 10 + '\n')
                            await print_ptk(
                                f"Detaching from chatbot {attached_chatbot}\n")
                            await print_ptk('=' * 10 + '\n')
                            attached_chatbot = None
                        case 'attach':
                            await print_ptk(
                                f"Select chatbot ({
                                    ', '.join(map(str, sorted(chatbots.keys())))})\n")
                            input_evt.set()
                            new_chatbot_id = int(await input_queue.get())
                            assert new_chatbot_id in chatbots.keys()
                            await print_ptk('=' * 10 + '\n')
                            await print_ptk(
                                f"Attaching to chatbot {new_chatbot_id} (previously was {attached_chatbot})\n")
                            await print_ptk('=' * 10 + '\n')
                            attached_chatbot = new_chatbot_id
                            await print_ptk(
                                chatbots[attached_chatbot].screen_content)
                        case _:
                            await print_ptk(
                                f"Invalid command: {user_msg}\n")
                else:
                    await chatbots[attached_chatbot].input_queue.put(user_msg)
            case msg_passing.MainInterrupt():
                await print_ptk('\n' + '=' * 10 + '\n')
                await print_ptk("Interrupted!\n")
                await print_ptk('=' * 10 + '\n')


def main():
    asyncio.run(amain())


if __name__ == '__main__':
    main()
