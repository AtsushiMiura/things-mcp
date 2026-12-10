import pytest

from things_mcp import server


@pytest.mark.parametrize("tool,kwargs", [
    (server.update_todo, {"id": "a"}),
    (server.update_project, {"id": "a"}),
    (server.bulk_update_todos, {"ids": ["a", "b"]}),
])
@pytest.mark.parametrize("token", [None, " ", OSError("read failed")])
async def test_token_unavailable_stops_before_dispatch(mocker, tool, kwargs, token):
    mocker.patch("things.token", side_effect=[token])
    dispatch = mocker.patch.object(server.url_scheme, "execute_url")
    with pytest.raises(ValueError, match="not sent"):
        await tool(**kwargs, completed=True)
    dispatch.assert_not_called()


@pytest.mark.parametrize("tool", [server.update_todo, server.update_project])
async def test_completion_waits_for_status(mocker, tool):
    mocker.patch("things.token", return_value="test")
    dispatch = mocker.patch.object(server.url_scheme, "execute_url")
    read = mocker.patch("things.get", side_effect=[{"status": "incomplete"}, {"status": "completed"}])
    assert "Confirmed completion" in await tool(id="a", completed=True)
    assert read.call_args_list == [mocker.call("a"), mocker.call("a")]
    dispatch.assert_called_once()


async def test_partial_bulk_failure_identifies_unconfirmed_ids(mocker):
    mocker.patch("things.token", return_value="test")
    dispatch = mocker.patch.object(server.url_scheme, "execute_url")
    mocker.patch("things.get", side_effect=lambda uid: {"status": "completed"} if uid == "done" else None)
    with pytest.raises(ValueError, match="unconfirmed IDs: missing"):
        await server.bulk_update_todos(ids=["done", "missing"], completed=True)
    dispatch.assert_called_once()
