import asyncio
import datetime
import typing

import ollama

from . import msg_passing, tools, tui


class ChatBot:
    chatbot_id: int
    model_name: str
    llm_msgs: typing.List[typing.Dict[str, str]]
    ollama_cl: ollama.AsyncClient
    main_queue: asyncio.Queue
    input_queue: asyncio.Queue
    awaiting_msg: bool
    screen_content: str
    chat_entries: typing.List[tui.ChatEntry]
    chat_entries_dirty: asyncio.Event
    inference_semaphore: asyncio.Semaphore

    def __init__(
            self,
            chatbot_id: int,
            ollama_cl: ollama.AsyncClient,
            main_queue: asyncio.Queue,
            chat_entries_dirty: asyncio.Event,
            inference_semaphore: typing.Optional[asyncio.Semaphore] = None):
        self.chatbot_id = chatbot_id
        self.model_name = 'gemma4:e4b'
        self.llm_msgs = []
        self.ollama_cl = ollama_cl
        self.main_queue = main_queue
        self.input_queue = asyncio.Queue()
        self.awaiting_msg = True
        self.screen_content = ''
        self.chat_entries = []
        self.chat_entries_dirty = chat_entries_dirty
        self.inference_semaphore = inference_semaphore or asyncio.Semaphore(1)

    async def worker_task(self):
        while True:
            if self.awaiting_msg:
                await self.main_queue.put(
                    msg_passing.MainAwaitInputMsg(self.chatbot_id))
                in_msg = await self.input_queue.get()
                self.llm_msgs.append({'role': 'user', 'content': in_msg})

                self.awaiting_msg = False

            # await self.print("Generating...\n")
            self.chat_entries.append(tui.ChatSystemEntry(
                "Generating...", datetime.datetime.now()))
            self.chat_entries_dirty.set()

            async with self.inference_semaphore:
                self.chat_entries.append(tui.ChatAssistantEntry(
                    self.chatbot_id,
                    '',
                    None,
                    0,
                    0.0,
                    0,
                    0.0,
                    False,
                    datetime.datetime.now()))

                resp_stream = await self.ollama_cl.chat(
                    model=self.model_name,
                    messages=self.llm_msgs,
                    tools=tools.tools_list,
                    stream=True,
                    keep_alive='10m')
                prev_status = ''
                full_thinking = ""
                full_resp = ""
                tool_calls_reqs = []
                async for chunk in resp_stream:
                    thinking = chunk.message.thinking
                    if thinking:
                        if prev_status != 'think':
                            # await self.print("\n## Thinks:\n")
                            prev_status = 'think'
                        # await self.print(thinking)
                        if self.chat_entries[-1].thinking is None:
                            self.chat_entries[-1].thinking = ''
                        self.chat_entries[-1].thinking += thinking
                        full_thinking += thinking

                    cont = chunk.message.content
                    if cont:
                        if prev_status != 'response':
                            # await self.print("\n## Responds:\n")
                            prev_status = 'response'
                        # await self.print(cont)
                        self.chat_entries[-1].msg += cont
                        full_resp += cont

                    tool_calls = chunk.message.tool_calls
                    if tool_calls:
                        # for tc in tool_calls:
                        #     await self.print(
                        #         f"\n## Calls tool {tc.function.name}\n")
                        tool_calls_reqs.extend(tool_calls)

                    self.chat_entries[-1].in_tokens = chunk.prompt_eval_count
                    self.chat_entries[-1].in_dur = (chunk.prompt_eval_duration or 0) / (10**9)
                    self.chat_entries[-1].out_tokens = chunk.eval_count
                    self.chat_entries[-1].out_dur = (chunk.eval_duration or 0) / (10**9)
                    if chunk.done:
                        # await self.print(f"\n## Done! Tokens used: {chunk.prompt_eval_count} input and {chunk.eval_count} output\n")
                        self.chat_entries[-1].done = True
                        self.awaiting_msg = True

                    self.chat_entries_dirty.set()

                # await self.print('\n')

                assistant_msg = {'role': 'assistant', 'content': full_resp}
                if full_thinking:
                    assistant_msg['thinking'] = full_thinking
                if tool_calls_reqs:
                    assistant_msg['tool_calls'] = tool_calls_reqs
                self.llm_msgs.append(assistant_msg)

                if len(tool_calls_reqs) > 0:
                    for tc in tool_calls_reqs:
                        t_name = tc.function.name
                        t_args = tc.function.arguments
                        # await self.print(
                        #     f"## Executing tool {t_name} with args {t_args}\n")
                        self.chat_entries.append(tui.ChatToolEntry(
                            self.chatbot_id,
                            t_name,
                            t_args,
                            "Unknown tool!",
                            0,
                            datetime.datetime.now()))

                        t_result = None
                        # TODO
                        t_result = 'Unknown tool!'
                        self.llm_msgs.append(
                            {'role': 'tool', 'tool_name': t_name, 'content': str(t_result)})
                    self.awaiting_msg = False
