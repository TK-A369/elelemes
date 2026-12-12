import abc
import asyncio
import dataclasses
import typing


# ====
# Main
# ====
class MainMsg(abc.ABC):
    pass


@dataclasses.dataclass
class MainTextMsg(MainMsg):
    chatbot_id: typing.Optional[int]
    text: str


@dataclasses.dataclass
class MainAwaitInputMsg(MainMsg):
    chatbot_id: int


@dataclasses.dataclass
class MainInputAvailableMsg(MainMsg):
    msg: str


@dataclasses.dataclass
class MainInterrupt(MainMsg):
    pass


@dataclasses.dataclass
class MainShutdown(MainMsg):
    pass


@dataclasses.dataclass
class MainAttachChatbot(MainMsg):
    chatbot_id: typing.Optional[int]


# ===
# TUI
# ===
class TuiAppMsg(abc.ABC):
    pass


@dataclasses.dataclass
class TuiAppPrintMsg(TuiAppMsg):
    text: str
