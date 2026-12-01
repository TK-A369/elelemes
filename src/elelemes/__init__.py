import asyncio

# import aioconsole as aioc
import prompt_toolkit as ptk
import ollama

from . import tools, tui, chatbot, msg_passing


async def amain():
    ptk.print_formatted_text("Hello world!")

    input_queue = asyncio.Queue()
    input_evt = asyncio.Event()
    prompt_session = ptk.PromptSession()
    asyncio.create_task(tui.read_input_task(
        input_queue, input_evt, prompt_session))

    next_chatbot_id = 0

    def get_chatbot_id():
        nonlocal next_chatbot_id
        res = next_chatbot_id
        next_chatbot_id += 1
        return res

    ollama_cl = ollama.AsyncClient()

    chatbots: typing.Dict[int, chatbot.ChatBot] = {}
    tui_queue = asyncio.Queue()
    inference_semaphore = asyncio.Semaphore(1)
    attached_chatbot: typing.Optional[int] = None

    def new_chatbot():
        nonlocal chatbots
        nonlocal attached_chatbot
        cb_id = get_chatbot_id()
        cb = chatbot.ChatBot(cb_id, ollama_cl, tui_queue, inference_semaphore)
        chatbots[cb_id] = cb
        attached_chatbot = cb_id
        asyncio.create_task(cb.worker_task())
    new_chatbot()

    new_user_msg = True
    while True:
        tui_msg: msg_passing.TuiMsg = await tui_queue.get()
        match tui_msg:
            case msg_passing.TuiTextMsg(chatbot_id, text):
                if chatbot_id == attached_chatbot:
                    ptk.print_formatted_text(text, end='', flush=True)
            case msg_passing.TuiAwaitInputMsg(chatbot_id):
                ptk.print_formatted_text(f"(chatbot {chatbot_id})")
                input_evt.set()
                user_msg = await input_queue.get()
                await chatbots[attached_chatbot or 0].input_queue.put(user_msg)


def main():
    asyncio.run(amain())


if __name__ == '__main__':
    main()
