import asyncio
import dataclasses
import typing

import ollama

from . import tui

@dataclasses.dataclass
class ToolDefinition:
    name: str
    descr: str
    params: ollama.Tool.Function.Parameters


tools_defs = [
    ToolDefinition(
        'power',
        'Raise a to the power of b',
        {
            'type': 'object',
            'required': ['a', 'b'],
            'properties': {
                'a': {'type': 'number', 'description': 'The base for exponentiation'},
                'b': {'type': 'number', 'description': 'The exponent'}}})]
#     ToolDefinition(
#         'bc',
#         'Run `bc` - a standard arbitrary precision calculator commonly found on Unix-like systems.',
#         {
#             'type': 'object',
#             'required': ['expr'],
#             'properties': {
#                 'expr': {'type': 'string', 'description': 'Input for `bc` executable'}
#             }
#         },
#         None),
#     {
#         'type': 'function',
#         'function': {
#             'name': 'python_exec',
#             'description': 'Run the Python 3.12 interpreter. It will be executed in an isolated container. The program may not expect data on stdin (i.e. call `input`). The results should be printed to stdout. This tool will return an object with two fields: `stdout` and `stderr` - two strings containing the scripts\'s stdout and stderr, respectively, which are expected to be UTF-8 encoded.',
#             'parameters': {
#                 'type': 'object',
#                 'required': ['code'],
#                 'properties': {
#                     'code': {'type': 'string', 'description': 'The Python source code to execute'}
#                 }
#             }
#         }
#     },
#     {
#         'type': 'function',
#         'function': {
#             'name': 'ed_editor',
#             'description': 'Run the Ed editor. It is a line-based editor originating from Unix, whose commonly used derivative, `sed`, is often used in shell scripts. The editor will receive editing instructions provided as parameter to this tool and perform specified operations. Everything printed by Ed will be returned. If modifications should be saved, an appropriate command must be added at the end of instructions. Common commands include: `i` for insert before, `a` for insert after, `w` for write, `p` for print, `n` for print with line number annotations. Commands might be preceded with a line selector, like number or `%` (entire buffer).',
#             'parameters': {
#                 'type': 'object',
#                 'required': ['instructions'],
#                 'properties': {
#                     'file': {'type': 'string', 'description': 'File to work on. This parameter might be ommited to start with empty buffer'},
#                     'instructions': {'type': 'string', 'description': 'The instructions for Ed to execute. If the file should be saved, a write instruction should be added here.'}
#                 }
#             }
#         }
#     }
# ]

tools_list = [
    {
        'type': 'function',
        'function': {
            'name': t.name,
            'description': t.descr,
            'parameters': t.params}} \
    for t in tools_defs]

class ToolCaller:
    tools_fns: typing.Dict[str, typing.Callable[[dict], typing.Awaitable[str]]]
    chat_entries: typing.List[tui.ChatEntry]
    chat_entries_dirty: asyncio.Event

    def __init__(self, chat_entries_dirty: asyncio.Event):
        self.tools_fns = {
                'power': ToolCaller._tool_power}
        self.chat_entries = []
        self.chat_entries_dirty = chat_entries_dirty

    async def call_tools(self, tool_calls_reqs) -> typing.List[typing.Dict[str, typing.Any]]:
        response_msgs = []

        for tc in tool_calls_reqs:
            t_name = tc.function.name
            t_args = tc.function.arguments

            if t_name in self.tools_fns:
                t_result = await self.tools_fns[t_name](t_args)
            else:
                t_result = "Unknown tool!"
            response_msgs.append(
                {'role': 'tool', 'tool_name': t_name, 'content': str(t_result)})

        return response_msgs
    
    @staticmethod
    async def _tool_power(args: dict):
        a = args['a']
        b = args['b']
        return f"{a**b}"
