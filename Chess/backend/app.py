from flask import Flask, request, jsonify
from flask_cors import CORS
from chess_engine import ChessEngine

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})


@app.route("/")
def home():
    return "Chess AI backend is running...."


@app.route("/api/move", methods=["POST", "OPTIONS"])
def handle_move():
    if request.method == "OPTIONS":
        return "", 200

    try:
        data = request.get_json(silent=True) or {}
        board_state = data.get("boardState")
        from_sq = data.get("from")
        to_sq = data.get("to")
        player_color = data.get("color", "w")
<<<<<<< HEAD
=======
        castling_rights = data.get("castlingRights")
>>>>>>> b32f209 (Sync castlingRights across /api/move and frontend board state)

        if not isinstance(board_state, dict) or not from_sq or not to_sq:
            return jsonify({
                "valid": False,
                "message": "Missing boardState, from, or to in request"
            }), 400

<<<<<<< HEAD
        engine = ChessEngine(board_state)
=======
        engine = ChessEngine(board_state, castling_rights=castling_rights)
>>>>>>> b32f209 (Sync castlingRights across /api/move and frontend board state)
        move_result = engine.process_move(from_sq, to_sq, player_color)

        if not move_result.get("success"):
            return jsonify({
                "valid": False,
                "boardState": engine.board,
<<<<<<< HEAD
=======
                "castlingRights": engine.castling_rights,
>>>>>>> b32f209 (Sync castlingRights across /api/move and frontend board state)
                "currentPlayer": player_color,
                "isWhiteInCheck": engine.is_in_check("w"),
                "isBlackInCheck": engine.is_in_check("b"),
                "status": engine.get_game_status(player_color),
                "message": move_result.get("message", "Illegal move")
            }), 200

        next_color = "b" if player_color == "w" else "w"
        status = move_result.get("new_status", "normal")

<<<<<<< HEAD
        # If the game isn't over, let the AI respond on its turn
=======
>>>>>>> b32f209 (Sync castlingRights across /api/move and frontend board state)
        if status not in ("checkmate", "stalemate") and next_color == "b":
            ai_from, ai_to = engine.find_best_move(ai_color=next_color)
            if ai_from and ai_to:
                engine.make_move(ai_from, ai_to)
                status = engine.get_game_status("w")
                next_color = "w"
            else:
                status = engine.get_game_status(next_color)

        return jsonify({
            "valid": True,
            "boardState": engine.board,
<<<<<<< HEAD
=======
            "castlingRights": engine.castling_rights,
>>>>>>> b32f209 (Sync castlingRights across /api/move and frontend board state)
            "currentPlayer": next_color,
            "isWhiteInCheck": engine.is_in_check("w"),
            "isBlackInCheck": engine.is_in_check("b"),
            "status": status
        }), 200

    except Exception as e:
        app.logger.error(f"Error in handle_move: {e}")
        return jsonify({
            "valid": False,
            "message": f"Server error: {e}"
        }), 500


if __name__ == "__main__":
    print("Starting Flask Server on http://127.0.0.1:5000")
<<<<<<< HEAD
    app.run(debug=True, port=5000)
=======
    app.run(debug=True, port=5000)
>>>>>>> b32f209 (Sync castlingRights across /api/move and frontend board state)
