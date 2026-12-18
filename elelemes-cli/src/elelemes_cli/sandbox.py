import abc
import asyncio

class Sandbox(abc.ABC):
    @abc.abstractmethod
    async def start(self):
        ...

    @abc.abstractmethod
    async def stop(self):
        ...

class PodmanSandbox(Sandbox):
    async def start(self):
        self.proc = await asyncio.create_subprocess_exec(
            'podman',
            'run',
            '--rm',
            '-p', '9779:9779/tcp'
            'localhost/elelemes-delegate')
