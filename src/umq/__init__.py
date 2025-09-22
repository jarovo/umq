import abc
import socket as stdlib_socket
import enum
import dataclasses as dc
import uritools
import struct


class SocketType(enum.Enum):
    PULL = "PULL"
    PUSH = "PUSH"


PULL= SocketType.PULL
PUSH = SocketType.PUSH


LEN_TYPE = "!I"
LEN_TYPE_SIZE= struct.calcsize(LEN_TYPE)


def _parse_uri(uri: str):
    parts = uritools.urisplit(uri)
    if parts.scheme != "ipc":
        raise ValueError("Only ipc scheme is supported")
    if not parts.path:
        raise ValueError("Path is required for ipc socket")
    return parts.path


@dc.dataclass
class Socket(abc.ABC):

    _socket: stdlib_socket.socket

    abc.abstractmethod
    def bind(self, uri: str):
        ...

    @abc.abstractmethod
    def connect(self, uri: str):
        ...

    @abc.abstractmethod
    def send(self, data: bytes):
        ...

    @abc.abstractmethod
    def recv(self) -> bytes:
        ...    

    def close(self):
        if self._socket:
            self._socket.close()

    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_value, traceback):
        self.close()


@dc.dataclass
class StreamSocket(Socket):
    _socket: stdlib_socket.socket = dc.field(default_factory=lambda: stdlib_socket.socket(stdlib_socket.AF_UNIX, stdlib_socket.SOCK_STREAM))

    def bind(self, uri: str):
        path = _parse_uri(uri)
        self._socket.bind(path)
        self._socket.listen()

    def connect(self, uri: str):
        path = _parse_uri(uri)
        self._socket.connect(path)

    def send(self, data: bytes):
        size = struct.pack(LEN_TYPE, len(data))
        self._socket.send(size)
        self._socket.send(data)


    def recv(self) -> bytes:
        conn = self._socket.accept()[0]
        data = conn.recv(LEN_TYPE_SIZE)
        (size,) = struct.unpack(LEN_TYPE, data)
        chunk = conn.recv(size)
        if not chunk:
            raise ConnectionError("Socket connection broken")
        return chunk
        

@dc.dataclass
class DatagramSocket(Socket):

    _socket: stdlib_socket.socket = dc.field(default_factory=lambda: stdlib_socket.socket(stdlib_socket.AF_UNIX, stdlib_socket.SOCK_DGRAM))

    def bind(self, uri: str):
        path = _parse_uri(uri)
        self._socket.bind(path)

    def connect(self, uri: str):
        path = _parse_uri(uri)
        self._socket.connect(path)

    def send(self, data: bytes):
        data += b'\0'  # Null byte to indicate end of message
        size = struct.pack(LEN_TYPE, len(data))
        self._socket.send(size)
        self._socket.send(data)

    def recv(self) -> bytes:
        data = self._socket.recv(LEN_TYPE_SIZE)
        (size,) = struct.unpack(LEN_TYPE, data)
        chunk = self._socket.recv(size)
        if not chunk:
            raise ConnectionError("Socket connection broken")
        return chunk[:-1]  # Remove null byte
    

@dc.dataclass
class Context:
    sockets: list[Socket] = dc.field(default_factory=list)

    def _create_socket(self, socket_type: SocketType) -> Socket:
        if socket_type == SocketType.PULL:
            return DatagramSocket()
        elif socket_type == SocketType.PUSH:
            return DatagramSocket()
        else:
            raise ValueError(f"Unknown socket type: {socket_type}")

    def socket(self, socket_type: SocketType) -> Socket:
        sock = self._create_socket(socket_type)
        self.sockets.append(sock)
        return sock

    def __del__(self):
        for s in self.sockets:
            s.close()