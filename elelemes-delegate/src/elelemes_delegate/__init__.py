import asyncio
import json

from . import ipc, text_files

async def client_worker(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    print("Client connected")
    while True:
        l = await reader.readline()
        req = ipc.IpcMsg.from_dict(json.loads(l))

        match req:
            case ipc.IpcReqReadTextFile(path):
                content = text_files.read_text_file(path)
                writer.write(bytes(
                    json.dumps(ipc.IpcRespText(req.req_id, content).to_dict()),
                    'utf8'))
                await writer.drain()


async def amain():
    print("Hello world!")
    ipc_server = await asyncio.start_server(client_worker, '127.0.0.1', 9779)
    async with ipc_server:
        await ipc_server.serve_forever()


def main():
    asyncio.run(amain())


if __name__ == '__main__':
    main()
