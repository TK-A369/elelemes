import abc
import dataclasses


class MainMsg(abc.ABC):
    pass


@dataclasses.dataclass
class MainTextMsg(MainMsg):
    chatbot_id: int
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


class TuiAppMsg(abc.ABC):
    pass


@dataclasses.dataclass
class TuiAppPrintMsg(TuiAppMsg):
    text: str
