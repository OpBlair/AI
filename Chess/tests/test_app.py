import pytest
from backend.app import app

@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def _empty_board() -> dict[str, str | None]:
    cols = ["a", "b", "c", "d", "e", "f", "g", "h"]
    return {f"{col}{row}": None for row in range(1, 9) for col in cols}


def test_api_move_increments_and_resets_halfmove_clock(client):
    board = _empty_board()
    board["e1"] = "wk"
    board["e8"] = "bk"
    board["a2"] = "wp"

    res1 = client.post(
        "/api/move",
        json={
            "boardState": board,
            "from": "e1",
            "to": "f1",
            "color": "w",
            "halfmoveClock": 0,
        },
    )
    assert res1.status_code == 200
    data1 = res1.get_json()
    assert data1["valid"] is True
    assert data1["halfmoveClock"] == 1
    assert data1["status"] == "normal"
    assert data1["gameOver"] is False

    res2 = client.post(
        "/api/move",
        json={
            "boardState": data1["boardState"],
            "from": "a2",
            "to": "a3",
            "color": "w",
            "halfmoveClock": data1["halfmoveClock"],
        },
    )
    assert res2.status_code == 200
    data2 = res2.get_json()
    assert data2["valid"] is True
    assert data2["halfmoveClock"] == 0


def test_api_move_fifty_move_rule_triggers_draw(client):
    board = _empty_board()
    board["e1"] = "wk"
    board["e8"] = "bk"
    board["g1"] = "wn"
    board["a7"] = "bp"

    res = client.post(
        "/api/move",
        json={
            "boardState": board,
            "from": "g1",
            "to": "f3",
            "color": "w",
            "halfmoveClock": 99,
        },
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["valid"] is True
    assert data["halfmoveClock"] == 100
    assert data["status"] == "draw"
    assert data["gameOver"] is True
    assert data["winner"] == "draw"


def test_api_ai_move_returns_legal_move_and_updates_halfmove_clock(client):
    board = _empty_board()
    board["e1"] = "wk"
    board["e8"] = "bk"
    board["g8"] = "bn"
    board["a7"] = "bp"

    res = client.post(
        "/api/ai-move",
        json={
            "boardState": board,
            "aiColor": "b",
            "halfmoveClock": 4,
        },
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["valid"] is True
    assert isinstance(data["move"], list) and len(data["move"]) == 2
    assert data["halfmoveClock"] == 5
    assert data["currentPlayer"] == "w"
    assert data["status"] == "normal"