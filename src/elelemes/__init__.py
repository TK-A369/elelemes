import asyncio

# import aioconsole as aioc
import prompt_toolkit as ptk
import ollama

from . import tools, tui, chatbot, msg_passing


async def amain():
    ptk.print_formatted_text("Hello world!")

    # input_queue = asyncio.Queue()
    # input_evt = asyncio.Event()
    main_queue = asyncio.Queue()
    # ptk_keybindings = ptk.key_binding.KeyBindings()
    # prompt_session = ptk.PromptSession(key_bindings=ptk_keybindings)
    # asyncio.create_task(tui.read_input_task(
    #     input_queue, input_evt, prompt_session))

    await tui.create_app(main_queue)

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
        tui_msg: msg_passing.TuiMsg = await main_queue.get()
        match tui_msg:
            case msg_passing.TuiTextMsg(chatbot_id, text):
                if chatbot_id == attached_chatbot:
                    ptk.print_formatted_text(text, end='', flush=True)
            case msg_passing.TuiAwaitInputMsg(chatbot_id):
                should_quit = False
                while True:
                    ptk.print_formatted_text(f"(chatbot {chatbot_id})")
                    user_msg = await input_queue.get()

                    if len(user_msg) > 0 and user_msg[0] == '/':
                        match user_msg[1:]:
                            case 'help' | '?':
                                ptk.print_formatted_text(
                                    "Available commands: TODO")
                            case 'exit':
                                ptk.print_formatted_text("Goodbye!")
                                should_quit = True
                                break
                            case 'detach':
                                ptk.print_formatted_text('=' * 10)
                                ptk.print_formatted_text(
                                    f"Detaching from chatbot {attached_chatbot}")
                                ptk.print_formatted_text('=' * 10)
                                attached_chatbot = None
                            case 'attach':
                                ptk.print_formatted_text(
                                    f"Select chatbot ({
                                        ', '.join(map(str, sorted(chatbots.keys())))})")
                                input_evt.set()
                                new_chatbot_id = int(await input_queue.get())
                                assert new_chatbot_id in chatbots.keys()
                                ptk.print_formatted_text('=' * 10)
                                ptk.print_formatted_text(
                                    f"Attaching to chatbot {new_chatbot_id} (previously was {attached_chatbot})")
                                ptk.print_formatted_text('=' * 10)
                                attached_chatbot = new_chatbot_id
                                ptk.print_formatted_text(
                                    chatbots[attached_chatbot].screen_content,
                                    end='',
                                    flush=True)
                            case _:
                                ptk.print_formatted_text(
                                    f"Invalid command: {user_msg}")
                    else:
                        break
                if should_quit:
                    break

                await chatbots[chatbot_id].input_queue.put(user_msg)
            case msg_passing.MainInputAvailableMsg(user_msg):
                if len(user_msg) > 0 and user_msg[0] == '/':
                    match user_msg[1:]:
                        case 'help' | '?':
                            ptk.print_formatted_text(
                                "Available commands: TODO")
                        case 'exit':
                            ptk.print_formatted_text("Goodbye!")
                            should_quit = True
                            break
                        case 'detach':
                            ptk.print_formatted_text('=' * 10)
                            ptk.print_formatted_text(
                                f"Detaching from chatbot {attached_chatbot}")
                            ptk.print_formatted_text('=' * 10)
                            attached_chatbot = None
                        case 'attach':
                            ptk.print_formatted_text(
                                f"Select chatbot ({
                                    ', '.join(map(str, sorted(chatbots.keys())))})")
                            input_evt.set()
                            new_chatbot_id = int(await input_queue.get())
                            assert new_chatbot_id in chatbots.keys()
                            ptk.print_formatted_text('=' * 10)
                            ptk.print_formatted_text(
                                f"Attaching to chatbot {new_chatbot_id} (previously was {attached_chatbot})")
                            ptk.print_formatted_text('=' * 10)
                            attached_chatbot = new_chatbot_id
                            ptk.print_formatted_text(
                                chatbots[attached_chatbot].screen_content,
                                end='',
                                flush=True)
                        case _:
                            ptk.print_formatted_text(
                                f"Invalid command: {user_msg}")
                else:
                    pass
            case msg_passing.MainInterrupt():
                ptk.print_formatted_text('\n' + ('=' * 10))
                ptk.print_formatted_text("Interrupted!")
                ptk.print_formatted_text('=' * 10)


def main():
    asyncio.run(amain())


if __name__ == '__main__':
    main()
