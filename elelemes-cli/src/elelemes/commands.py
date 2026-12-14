import asyncio
import dataclasses
import datetime
import typing

from . import msg_passing, chatbot, tui


@dataclasses.dataclass
class Command:
    name: str
    aliases: typing.List[str]
    descr: str


cmds = [
    Command(
        'help',
        ['?'],
        "Display the list of available commands and their descriptions"),
    Command(
        'exit',
        ['quit'],
        "Terminate the application"),
    Command(
        'detach',
        [],
        "Detach from the current chatbot"),
    Command(
        'attach',
        [],
        "Attach to a chatbot with given numeric ID"),
    Command(
        'list',
        ['ls'],
        "List all current chatbots")]
cmds_dict = {name: cmd for cmd in cmds for name in [cmd.name, *cmd.aliases]}


def tokenize_cmd(cmd_str: str):
    tokens = ['']
    quote_mode = False
    quote_escape_mode = False
    escape_lut = {
        '\"': '\"',
        '\\': '\\'}

    prev_ch = None
    for i, ch in enumerate(cmd_str):
        if quote_mode:
            if quote_escape_mode:
                tokens[-1] += escape_lut[ch]
                quote_escape_mode = False
            else:
                if ch == '\"':
                    quote_mode = False
                elif ch == '\\':
                    quote_escape_mode = True
                else:
                    tokens[-1] += ch
        else:
            if ch == '\"':
                quote_mode = True
            elif ch == ' ':
                if prev_ch != ' ':
                    tokens.append('')
            else:
                tokens[-1] += ch
        prev_ch = ch
    return tokens


class CmdExecutor:
    main_queue: asyncio.Queue
    chatbots: typing.Dict[int, chatbot.ChatBot]
    cmd_fns: typing.Dict[str, typing.Callable[[typing.List[str]], typing.Awaitable[None]]]
    print_system: typing.Callable[[str], None]
    cmd_system_chat_entries: typing.List[tui.ChatEntry]
    chat_entries_dirty: asyncio.Event

    def __init__(
            self,
            main_queue: asyncio.Queue,
            chatbots: typing.Dict[int, chatbot.ChatBot],
            chat_entries_dirty: asyncio.Event):
        self.main_queue = main_queue
        self.chatbots = chatbots
        self.cmd_system_chat_entries = []
        self.chat_entries_dirty = chat_entries_dirty

        def print_system(s: str):
            self.cmd_system_chat_entries.append(tui.ChatSystemEntry(
                s,
                datetime.datetime.now()))
            self.chat_entries_dirty.set()
        self.print_system = print_system

        async def _cmd_help(args: typing.List[str]):
            msg = "Available commands:"
            for c in cmds:
                aliases = f" (a.k.a. {', '.join(c.aliases)})"
                msg += f"\n - {c.name}{aliases} - {c.descr}"
            print_system(msg)

        async def _cmd_exit(args: typing.List[str]):
            self.main_queue.put_nowait(msg_passing.MainShutdown())

        async def _cmd_detach(args: typing.List[str]):
            self.main_queue.put_nowait(msg_passing.MainAttachChatbot(None))

        async def _cmd_attach(args: typing.List[str]):
            if len(args) == 2:
                self.main_queue.put_nowait(
                    msg_passing.MainAttachChatbot(int(args[1])))
            else:
                print_system("Usage: /attach [id]")

        async def _cmd_list(args: typing.List[str]):
            chatbots_descrs = [
                f" - {cb_id} ({cb.model_name})" for cb_id, cb in chatbots.items()]
            print_system(
                f"Existing chatbots:\n{'\n'.join(chatbots_descrs)}")

        self.cmd_fns = {
            'help': _cmd_help,
            'exit': _cmd_exit,
            'detach': _cmd_detach,
            'attach': _cmd_attach,
            'list': _cmd_list}

    async def exec(self, cmd_str: str):
        tokens = tokenize_cmd(cmd_str)
        if tokens[0] in cmds_dict:
            cmd = cmds_dict[tokens[0]]
            await self.cmd_fns[cmd.name](tokens)
        else:
            self.print_system(
                f"Command \"/{tokens[0]}\" doesn't exist - type /help for a list of available commands")

    def make_cmd_system_chat_entries_source(self):
        async def cmd_system_chat_entries_source():
            return self.cmd_system_chat_entries
        return cmd_system_chat_entries_source
