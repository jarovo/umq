import typing
import umq
import zmq
import pytest


@pytest.mark.parametrize("lib", [umq, zmq])
@pytest.mark.parametrize("rep", [0, 1, 10, 100, 1000])
@pytest.mark.parametrize("rounds", [1, 10, 100])
def test_one_to_one_communication(tmpdir, lib: typing.Any, rep: int, rounds: int):
    path = str(tmpdir / "socket")
    uri = f"ipc://{path}"
    
    pull_context = lib.Context()
    push_context = lib.Context()

    with pull_context.socket(lib.PULL) as pull, push_context.socket(lib.PUSH) as push:
        pull.bind(uri)
        push.connect(uri)

        for i in range(rounds):
            msg = "Hello, World!" * rep
            push.send(msg.encode())
            data = pull.recv()
            assert data.decode() == msg

@pytest.mark.parametrize("lib", [umq, zmq])
@pytest.mark.parametrize("rep", [0, 1, 10, 100, 1000])
@pytest.mark.parametrize("rounds", [1, 10, 100])
def test_one_to_many_communication(tmpdir, lib: typing.Any, rep: int, rounds: int):
    path = str(tmpdir / "socket")
    uri = f"ipc://{path}"
    
    pull1_context = lib.Context()
    pull2_context = lib.Context()
    push_context = lib.Context()

    with pull1_context.socket(lib.PULL) as pull1, pull2_context.socket(lib.PULL) as pull2, push_context.socket(lib.PUSH) as push:
        pull1.bind(uri)
        pull2.connect(uri)
        push.connect(uri)

        for i in range(rounds):
            msg = "Hello, World!" * rep
            push.send(msg.encode())
            data1 = pull1.recv()
            data2 = pull2.recv()
            assert data1.decode() == msg or data2.decode() == msg
            assert not (data1.decode() == msg and data2.decode() == msg)