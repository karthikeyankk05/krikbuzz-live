"""Fan-out to connected clients, one bounded queue each."""
import asyncio

QUEUE_SIZE = 200
MAX_CLIENTS = 1000


class Client:
    def __init__(self, match_id: str):
        self.match_id = match_id
        self.queue: asyncio.Queue[dict] = asyncio.Queue(QUEUE_SIZE)
        self.overflowed = False


class Hub:
    def __init__(self) -> None:
        self.clients: set[Client] = set()
        self.loop: asyncio.AbstractEventLoop | None = None
        self.wake: asyncio.Event | None = None

    def start(self) -> None:
        self.loop = asyncio.get_running_loop()
        self.wake = asyncio.Event()

    def register(self, match_id: str) -> Client:
        client = Client(match_id)
        self.clients.add(client)
        return client

    def unregister(self, client: Client) -> None:
        self.clients.discard(client)

    def publish(self, match_id: str, message: dict) -> None:
        """Must run on the event loop. Never waits, so a slow client cannot delay others."""
        for client in list(self.clients):
            if client.match_id != match_id or client.overflowed:
                continue
            try:
                client.queue.put_nowait(message)
            except asyncio.QueueFull:
                client.overflowed = True  # it will reconnect with ?since= and catch up

    def publish_threadsafe(self, match_id: str, message: dict) -> None:
        if self.loop and self.loop.is_running():
            self.loop.call_soon_threadsafe(self.publish, match_id, message)

    def notify(self) -> None:
        """Called from any thread after a ball is committed."""
        if self.loop and self.wake and self.loop.is_running():
            self.loop.call_soon_threadsafe(self.wake.set)


hub = Hub()
