import asyncio
import typing
import dataclasses

from . import msg_passing, chatbot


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
cmds_dict = {name: cmd for cmd in cmds for name in [cmd.name] + cmd.aliases}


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
    print_ptk: typing.Callable[[str], None]
    main_queue: asyncio.Queue
    cmd_fns: typing.Dict[str, typing.Callable[[typing.List[str]], None]]

    def __init__(self, main_queue: asyncio.Queue, chatbots: typing.Dict[int, chatbot.ChatBot]):
        self.main_queue = main_queue
        self.chatbots = chatbots

        def print_ptk(s: str):
            self.main_queue.put_nowait(msg_passing.MainTextMsg(None, s))
        self.print_ptk = print_ptk

        async def _cmd_help(args: typing.List[str]):
            print_ptk("Available commands:\n")
            for c in cmds:
                aliases = f" (a.k.a. {', '.join(c.aliases)})"
                print_ptk(f" - {c.name}{aliases} - {c.descr}\n")

        async def _cmd_exit(args: typing.List[str]):
            self.main_queue.put_nowait(msg_passing.MainShutdown())

        async def _cmd_detach(args: typing.List[str]):
            self.main_queue.put_nowait(msg_passing.MainAttachChatbot(None))

        async def _cmd_attach(args: typing.List[str]):
            if len(args) == 2:
                self.main_queue.put_nowait(msg_passing.MainAttachChatbot(int(args[1])))
            else:
                print_ptk("Usage: /attach [id]\n")

        async def _cmd_list(args:typing.List[str]):
            chatbots_descrs = [f" - {cb_id} ({cb.model_name})" for cb_id, cb in chatbots.items()]
            print_ptk(f"Existing chatbots: \n{'\n'.join(chatbots_descrs)}\n")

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
            self.print_ptk(
                f"Command \"/{tokens[0]}\" doesn't exist - type /help for a list of available commands\n")
