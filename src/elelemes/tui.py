import abc
import asyncio
import dataclasses
import datetime
import typing

import prompt_toolkit as ptk

from . import msg_passing


# ChatMsg and its derived classes respresent messages visible to the user
class ChatEntry(abc.ABC):
    @property
    @abc.abstractmethod
    def timestamp(self):
        ...


@dataclasses.dataclass
class ChatUserEntry(ChatEntry):
    chatbot_id: int
    msg: str
    _timestamp: datetime.datetime

    def __str__(self):
        return f"User:\n{self.msg}"

    @property
    def timestamp(self):
        return self._timestamp


@dataclasses.dataclass
class ChatAssistantEntry(ChatEntry):
    chatbot_id: str
    msg: str
    thinking: typing.Optional[str]
    in_tokens: int
    out_tokens: int
    _timestamp: datetime.datetime

    def __str__(self):
        tokens_str = f"(tokens usage: {self.in_tokens} input and {self.out_tokens} output)"
        thinking_str = f"Thinks:\n{self.thinking}\n" if self.thinking is not None else ""
        return f"Chatbot:\n{thinking_str}Responds:\n{self.msg}\n{tokens_str}"

    @property
    def timestamp(self):
        return self._timestamp


@dataclasses.dataclass
class ChatToolEntry(ChatEntry):
    tool_name: str
    tool_args: typing.Any
    tool_resp: str
    tool_duration: float
    _timestamp: datetime.datetime

    def __str__(self):
        return f"Tool {self.tool_name}({repr(self.tool_args)}):\n{self.tool_resp}\n(took {self.tool_duration}s)"

    @property
    def timestamp(self):
        return self._timestamp


@dataclasses.dataclass
class ChatSystemEntry(ChatEntry):
    msg: str
    _timestamp: datetime.datetime

    def __str__(self):
        return f"System:\n{self.msg}"

    @property
    def timestamp(self):
        return self._timestamp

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


class TuiManager:
    main_queue: asyncio.Queue
    scroll_row: int
    ptk_app: ptk.Application
    tui_app_queue: asyncio.Queue
    main_view_control: ptk.layout.controls.FormattedTextControl
    main_view_window: ptk.layout.Window
    user_input_window: ptk.layout.Window
    chat_entries_sources: typing.Dict[str, typing.Callable[[], typing.Awaitable[typing.Iterable[ChatEntry]]]]
    chat_entries_dirty: asyncio.Event

    def __init__(
            self,
            main_queue: asyncio.Queue):
        self.main_queue = main_queue
        self.scroll_row = 0
        self.chat_entries_sources = {}
        self.chat_entries_dirty = asyncio.Event()
        self.chat_entries_dirty.set()

        main_view_kb = ptk.key_binding.KeyBindings()
        self.main_view_control = ptk.layout.controls.FormattedTextControl(
            "",
            get_cursor_position=lambda: ptk.data_structures.Point(
                0, self.scroll_row),
            key_bindings=main_view_kb)
        self.main_view_window = ptk.layout.Window(
            self.main_view_control,
            height=ptk.layout.Dimension(preferred=1000),
            wrap_lines=True)

        buffer = ptk.buffer.Buffer()
        user_input_kb = ptk.key_binding.KeyBindings()
        user_input_control = ptk.layout.controls.BufferControl(
            buffer,
            key_bindings=user_input_kb)
        self.user_input_window = ptk.layout.Window(
            user_input_control,
            height=ptk.layout.Dimension(min=1))

        root_container = ptk.layout.containers.HSplit([
            self.main_view_window,
            ptk.layout.Window(
                char='=',
                height=1),
            self.user_input_window])
        layout = ptk.layout.Layout(root_container)
        kb = ptk.key_binding.KeyBindings()
        self.ptk_app = ptk.Application(
            full_screen=True,
            key_bindings=kb,
            layout=layout)

        @kb.add('c-q')
        def kb_exit(event):
            event.app.exit()

        focused_index = 1

        @kb.add('c-n')
        def kb_next(event):
            nonlocal focused_index
            if focused_index >= 1:
                focused_index = 0
            else:
                focused_index += 1
            elems = [self.main_view_window, self.user_input_window]
            layout.focus(elems[focused_index])

        @user_input_kb.add('enter')
        async def kb_prompt_enter(event):
            await self.main_queue.put(msg_passing.MainInputAvailableMsg(buffer.document.text))
            buffer.set_document(ptk.document.Document())

        @main_view_kb.add('j')
        async def kb_down(event):
            self.scroll_row += 5
            info = self.main_view_window.render_info
            if info is not None:
                self.scroll_row = min(
                    self.scroll_row, info.ui_content.line_count - 1)
            self.ptk_app.invalidate()

        @main_view_kb.add('k')
        async def kb_up(event):
            self.scroll_row -= 5
            self.scroll_row = max(self.scroll_row, 0)
            self.ptk_app.invalidate()

        self.tui_app_queue = asyncio.Queue()

        asyncio.create_task(self.ptk_app.run_async())
        asyncio.create_task(self.worker())

    async def worker(self):
        while True:
            await self.chat_entries_dirty.wait()
            chat_entries = []
            for name, chat_entry_src in self.chat_entries_sources.items():
                chat_entries.extend(await chat_entry_src())
            chat_entries.sort(key=lambda x: x.timestamp.timestamp())
            content = '\n\n'.join(map(str, chat_entries))
            self.main_view_control.text = content
            self.ptk_app.invalidate()
            await asyncio.sleep(0.2) # To prevent update flood

            # msg = await self.tui_app_queue.get()
            # match msg:
            #     case msg_passing.TuiAppPrintMsg(text):
            #         info = self.main_view_window.render_info
            #         prev_line_count = None
            #         if info is not None:
            #             prev_line_count = info.ui_content.line_count
            #         self.main_view_control.text += text
            #         if self.scroll_row + 1 == prev_line_count:
            #             self.scroll_row = self.main_view_window.render_info.ui_content.line_count - 1
            #         self.ptk_app.invalidate()
