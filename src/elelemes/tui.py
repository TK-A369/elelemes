import asyncio

import prompt_toolkit as ptk

from . import msg_passing


# async def read_input_task(
#         input_queue: asyncio.Queue,
#         input_evt: asyncio.Event,
#         prompt_session: ptk.PromptSession):
#     while True:
#         # await input_evt.wait()
#         input_evt.clear()
#         with ptk.patch_stdout.patch_stdout():
#             msg = await prompt_session.prompt_async("> ")
#         await input_queue.put(msg)


async def create_app(
        main_queue: asyncio.Queue):
    kb = ptk.key_binding.KeyBindings()
    main_view = ptk.layout.controls.FormattedTextControl(
        "Hello world!\nLorem ipsum dolor sit amet")
    buffer = ptk.buffer.Buffer()
    layout = ptk.layout.Layout(ptk.layout.containers.HSplit([
        ptk.layout.Window(
            main_view,
            height=ptk.layout.Dimension(preferred=1000)),
        ptk.layout.Window(
            char='=',
            height=1),
        ptk.layout.Window(
            ptk.layout.controls.BufferControl(buffer),
            height=ptk.layout.Dimension(min=1))]))
    ptk_app = ptk.Application(
        full_screen=True,
        key_bindings=kb,
        layout=layout)

    @kb.add('c-q')
    def kb_exit(event):
        event.app.exit()

    @kb.add('enter')
    async def kb_prompt_enter(event):
        await main_queue.put(msg_passing.MainInputAvailableMsg(buffer.document.text))
        buffer.set_document(ptk.document.Document())
        main_view.text += "\nabc"

    asyncio.create_task(ptk_app.run_async())
