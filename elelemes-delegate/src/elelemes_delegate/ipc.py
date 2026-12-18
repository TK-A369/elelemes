import abc
import dataclasses


class IpcMsg(abc.ABC):
    @staticmethod
    def from_dict(d: dict) -> "IpcMsg":
        result = ipc_clss[d['type']]()
        for k, v in d.items():
            if k != 'type':
                setattr(result, k, v)
        return result

    def to_dict(self) -> dict:
        result = self.__dict__.copy()
        result['type'] = self.__class__.__name__
        return result


class IpcRequest(IpcMsg):
    req_id: int


@dataclasses.dataclass
class IpcReqReadTextFile(IpcRequest):
    path: str = ''


class IpcResponse(IpcMsg):
    parent_id: int


@dataclasses.dataclass
class IpcRespText(IpcResponse):
    parent_id: int = None
    content: str = ''


ipc_clss = {
    cls.__name__: cls for cls in [
        IpcReqReadTextFile,
        IpcRespText]}
