"use strict";
// Chess board columns
const COLUMNS = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h'];
// Square colors
const lightSquare = 'bg-yellow-50'; // soft cream
const darkSquare = 'bg-amber-700'; // warm chocolate
// State and constants for interaction
let selectedSquare = null;
const highlightClass = 'ring-2 ring-blue-500 ring-inset';
// Track current turn ('w' for white, 'b' for black) - synced from backend
let currentPlayer = 'w';
let isRequestInFlight = false;
<<<<<<< HEAD
=======
let castlingRights = {
    wK: true,
    wQ: true,
    bK: true,
    bQ: true,
};
>>>>>>> b32f209 (Sync castlingRights across /api/move and frontend board state)
// Board state synced from backend
let boardState = {
    'a8': 'br', 'b8': 'bn', 'c8': 'bb', 'd8': 'bq', 'e8': 'bk', 'f8': 'bb', 'g8': 'bn', 'h8': 'br',
    'a7': 'bp', 'b7': 'bp', 'c7': 'bp', 'd7': 'bp', 'e7': 'bp', 'f7': 'bp', 'g7': 'bp', 'h7': 'bp',
    'a2': 'wp', 'b2': 'wp', 'c2': 'wp', 'd2': 'wp', 'e2': 'wp', 'f2': 'wp', 'g2': 'wp', 'h2': 'wp',
    'a1': 'wr', 'b1': 'wn', 'c1': 'wb', 'd1': 'wq', 'e1': 'wk', 'f1': 'wb', 'g1': 'wn', 'h1': 'wr',
};
// Piece SVG path mapping
const pieceSVGMap = {
    'br': './assets/rookDark.svg',
    'bn': './assets/knightDark.svg',
    'bb': './assets/bishopDark.svg',
    'bq': './assets/queenDark.svg',
    'bk': './assets/kingDark.svg',
    'bp': './assets/pawnDark.svg',
    'wr': './assets/rookWhite.svg',
    'wn': './assets/knightWhite.svg',
    'wb': './assets/bishopWhite.svg',
    'wq': './assets/queenWhite.svg',
    'wk': './assets/kingWhite.svg',
    'wp': './assets/pawnWhite.svg',
};
// === Timing Helper ===
function sleep(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
}
// === Rendering ===
function renderPiece(square, pieceCode) {
    if (pieceCode && pieceSVGMap[pieceCode]) {
        const svgPath = pieceSVGMap[pieceCode];
        square.innerHTML = `<img src="${svgPath}" alt="${pieceCode}" class="w-10/12 h-10/12 object-contain">`;
    }
    else {
        square.innerHTML = '';
    }
}
function syncBoardDOM() {
    var _a;
    for (let row = 8; row >= 1; row--) {
        for (let colIndex = 0; colIndex < 8; colIndex++) {
            const squareId = `${COLUMNS[colIndex]}${row}`;
            const square = document.getElementById(squareId);
            if (square) {
                renderPiece(square, (_a = boardState[squareId]) !== null && _a !== void 0 ? _a : null);
            }
        }
    }
}
function createBoard() {
    var _a;
    const board = document.getElementById('chess-board');
    if (!board)
        return;
    board.innerHTML = '';
    for (let row = 8; row >= 1; row--) {
        for (let colIndex = 0; colIndex < 8; colIndex++) {
            const col = COLUMNS[colIndex];
            const squareId = `${col}${row}`;
            const isDarkSquare = (row + colIndex) % 2 === 0;
            const bgColor = isDarkSquare ? darkSquare : lightSquare;
            const square = document.createElement('div');
            square.id = squareId;
            square.dataset.row = row.toString();
            square.dataset.col = col;
            square.className = `
				w-full aspect-square flex items-center justify-center
				${bgColor} rounded-sm shadow-inner
				transition duration-200 ease-in-out
				hover:ring-2 hover:ring-blue-400 cursor-pointer hover:ring-inset
			`;
            renderPiece(square, (_a = boardState[squareId]) !== null && _a !== void 0 ? _a : null);
            board.appendChild(square);
        }
    }
}
// === Selection & Turn UI ===
const getHighlightClasses = () => highlightClass.split(' ');
function clearSelection() {
    if (selectedSquare) {
        selectedSquare.classList.remove(...getHighlightClasses());
        selectedSquare = null;
    }
}
function updateTurnIndicator(customText) {
    const indicator = document.getElementById('turn-indicator');
    const container = document.getElementById('turn-indicator-container');
    if (indicator && container) {
        const isWhite = currentPlayer === 'w';
        const label = isWhite ? 'White' : 'Black';
        indicator.classList.remove('text-stone-900', 'text-gray-200');
        indicator.classList.add(isWhite ? 'text-stone-900' : 'text-gray-200');
        container.classList.remove('bg-yellow-50', 'bg-amber-700');
        container.classList.add(isWhite ? 'bg-yellow-50' : 'bg-amber-700');
        indicator.textContent = customText !== null && customText !== void 0 ? customText : `${label} to Move`;
    }
}
function updateCheckVisuals(isCheck = false, color) {
    const kingCode = `${color}k`;
    let kingSq = null;
    for (const [sq, piece] of Object.entries(boardState)) {
        if (piece === kingCode) {
            kingSq = sq;
            break;
        }
    }
    document.querySelectorAll('[data-row]').forEach((el) => {
        el.classList.remove('ring-4', 'ring-red-500', 'shadow-[0_0_20px_rgba(239,68,68,0.8)]', 'animate-pulse');
    });
    if (!isCheck || !kingSq)
        return;
    const kingElement = document.getElementById(kingSq);
    if (kingElement) {
        kingElement.classList.add('ring-4', 'ring-red-500', 'shadow-[0_0_20px_rgba(239,68,68,0.8)]', 'animate-pulse');
    }
}
async function submitMoveToBackend(fromId, toId) {
    var _a;
    if (isRequestInFlight)
        return;
    isRequestInFlight = true;
<<<<<<< HEAD
    // Snapshot before previewing the player's move so illegal moves can revert cleanly
    const previousBoardState = Object.assign({}, boardState);
    const previousPlayer = currentPlayer;
    const movingColor = currentPlayer;
    // 1. Preview the player's move right away so they see their piece land
=======
    const previousBoardState = Object.assign({}, boardState);
    const previousCastlingRights = Object.assign({}, castlingRights);
    const previousPlayer = currentPlayer;
    const movingColor = currentPlayer;
>>>>>>> b32f209 (Sync castlingRights across /api/move and frontend board state)
    const movingPiece = (_a = boardState[fromId]) !== null && _a !== void 0 ? _a : null;
    if (movingPiece) {
        boardState[toId] = movingPiece;
        boardState[fromId] = null;
        syncBoardDOM();
    }
    if (movingColor === 'w') {
        currentPlayer = 'b';
        updateTurnIndicator('Black is thinking...');
    }
    try {
        const [response] = await Promise.all([
            fetch('http://127.0.0.1:5000/api/move', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    from: fromId,
                    to: toId,
                    color: movingColor,
                    boardState: previousBoardState,
<<<<<<< HEAD
                }),
            }),
            sleep(800), // Minimum pause so the player sees their move before AI replies
=======
                    castlingRights: previousCastlingRights,
                }),
            }),
            sleep(800),
>>>>>>> b32f209 (Sync castlingRights across /api/move and frontend board state)
        ]);
        if (!response.ok) {
            throw new Error(`HTTP error! Status: ${response.status}`);
        }
        const result = await response.json();
        if (result.valid === false) {
            console.log(result.message || `Illegal move: ${fromId} -> ${toId}`);
            boardState = previousBoardState;
<<<<<<< HEAD
=======
            castlingRights = previousCastlingRights;
>>>>>>> b32f209 (Sync castlingRights across /api/move and frontend board state)
            currentPlayer = previousPlayer;
            syncBoardDOM();
            updateTurnIndicator();
            return;
        }
<<<<<<< HEAD
        // 2. Sync authoritative board state (including AI's reply) from backend
=======
>>>>>>> b32f209 (Sync castlingRights across /api/move and frontend board state)
        if (result.boardState) {
            boardState = result.boardState;
            syncBoardDOM();
        }
<<<<<<< HEAD
=======
        if (result.castlingRights) {
            castlingRights = result.castlingRights;
        }
>>>>>>> b32f209 (Sync castlingRights across /api/move and frontend board state)
        if (result.currentPlayer) {
            currentPlayer = result.currentPlayer;
        }
        updateTurnIndicator();
        updateCheckVisuals(Boolean(result.isWhiteInCheck), 'w');
        updateCheckVisuals(Boolean(result.isBlackInCheck), 'b');
        if (result.status) {
            console.log(`Game status: ${result.status}`);
        }
    }
    catch (error) {
        console.error('Failed to communicate with backend:', error);
        boardState = previousBoardState;
<<<<<<< HEAD
=======
        castlingRights = previousCastlingRights;
>>>>>>> b32f209 (Sync castlingRights across /api/move and frontend board state)
        currentPlayer = previousPlayer;
        syncBoardDOM();
        updateTurnIndicator();
    }
    finally {
        isRequestInFlight = false;
    }
}
// === Click Handling ===
function handleSquareClick(event) {
    if (isRequestInFlight)
        return;
    const clickedElement = event.target;
    const square = clickedElement === null || clickedElement === void 0 ? void 0 : clickedElement.closest('[data-row]');
    if (!square)
        return;
    if (selectedSquare) {
        if (selectedSquare.id === square.id) {
            clearSelection();
            return;
        }
        const fromSquareId = selectedSquare.id;
        const toSquareId = square.id;
        clearSelection();
        void submitMoveToBackend(fromSquareId, toSquareId);
        return;
    }
    const piece = boardState[square.id];
    if (piece && piece.charAt(0) === currentPlayer) {
        square.classList.add(...getHighlightClasses());
        selectedSquare = square;
    }
}
document.addEventListener('DOMContentLoaded', () => {
    createBoard();
    updateTurnIndicator();
    const board = document.getElementById('chess-board');
    if (board) {
        board.addEventListener('click', handleSquareClick);
    }
});
