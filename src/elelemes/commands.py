import typing
import dataclasses


@dataclasses.dataclass
class Command:
    name: str
    aliases: typing.List[str]
    descr: str
    fn: typing.Callable[[typing.List[str], typing.Callable[[str], None]], None]


def _cmd_help(args: typing.List[str], print_ptk: typing.Callable[[str], None]):
    print_ptk("Available commands:\n")
    for c in cmds:
        aliases = f" (a.k.a. {', '.join(c.aliases)})"
        print_ptk(f" - {c.name}{aliases} - {c.descr}\n")


def _cmd_exit():
    pass


cmds = [
    Command(
        'help',
        ['?'],
        "Display the list of available commands and their descriptions",
        _cmd_help),
    Command(
        'exit',
        ['quit'],
        "Terminate the application",
        _cmd_exit)]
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
