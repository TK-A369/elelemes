import abc
import dataclasses


class TuiMsg(abc.ABC):
    pass


@dataclasses.dataclass
class TuiTextMsg(TuiMsg):
    chatbot_id: int
    text: str


@dataclasses.dataclass
class TuiAwaitInputMsg(TuiMsg):
    chatbot_id: int
