// Chess board columns
const COLUMNS: string[] = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h'];

// Square colors
const lightSquare: string = 'bg-yellow-50'; // soft cream
const darkSquare: string = 'bg-amber-700'; // warm chocolate

// State and constants for interaction
let selectedSquare: HTMLElement | null = null;
const highlightClass = 'ring-2 ring-blue-500 ring-inset';

// Track current turn ('w' for white, 'b' for black) - synced from backend
let currentPlayer: 'w' | 'b' = 'w';
let isRequestInFlight = false;

type PromotionPiece = 'q' | 'r' | 'b' | 'n';

interface CastlingRights {
	wK: boolean;
	wQ: boolean;
	bK: boolean;
	bQ: boolean;
}

interface MoveResponse {
	valid?: boolean;
	boardState?: Record<string, string | null>;
	castlingRights?: CastlingRights;
	currentPlayer?: 'w' | 'b';
	isWhiteInCheck?: boolean;
	isBlackInCheck?: boolean;
	status?: string;
	message?: string;
}

let castlingRights: CastlingRights = {
	wK: true,
	wQ: true,
	bK: true,
	bQ: true,
};

// Board state synced from backend
let boardState: Record<string, string | null> = {
	'a8': 'br', 'b8': 'bn', 'c8': 'bb', 'd8': 'bq', 'e8': 'bk', 'f8': 'bb', 'g8': 'bn', 'h8': 'br',
	'a7': 'bp', 'b7': 'bp', 'c7': 'bp', 'd7': 'bp', 'e7': 'bp', 'f7': 'bp', 'g7': 'bp', 'h7': 'bp',
	'a2': 'wp', 'b2': 'wp', 'c2': 'wp', 'd2': 'wp', 'e2': 'wp', 'f2': 'wp', 'g2': 'wp', 'h2': 'wp',
	'a1': 'wr', 'b1': 'wn', 'c1': 'wb', 'd1': 'wq', 'e1': 'wk', 'f1': 'wb', 'g1': 'wn', 'h1': 'wr',
};

// Piece SVG path mapping
const pieceSVGMap: Record<string, string> = {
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

function sleep(ms: number): Promise<void> {
	return new Promise((resolve) => setTimeout(resolve, ms));
}

// === Rendering ===

function renderPiece(square: HTMLElement, pieceCode: string | null): void {
	square.innerHTML = '';
	if (pieceCode && pieceSVGMap[pieceCode]) {
		const img = document.createElement('img');
		img.src = pieceSVGMap[pieceCode];
		img.alt = pieceCode;
		img.className = 'w-10/12 h-10/12 object-contain';
		square.appendChild(img);
	}
}

function syncBoardDOM(): void {
	for (let row = 8; row >= 1; row--) {
		for (let colIndex = 0; colIndex < 8; colIndex++) {
			const squareId = `${COLUMNS[colIndex]}${row}`;
			const square = document.getElementById(squareId);
			if (square) {
				renderPiece(square, boardState[squareId] ?? null);
			}
		}
	}
}

function createBoard(): void {
	const board = document.getElementById('chess-board') as HTMLElement | null;
	if (!board) return;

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

			renderPiece(square, boardState[squareId] ?? null);
			board.appendChild(square);
		}
	}
}

// === Selection & Turn UI ===

const getHighlightClasses = () => highlightClass.split(' ');

function clearSelection(): void {
	if (selectedSquare) {
		selectedSquare.classList.remove(...getHighlightClasses());
		selectedSquare = null;
	}
}

function updateTurnIndicator(customText?: string): void {
	const indicator = document.getElementById('turn-indicator');
	const container = document.getElementById('turn-indicator-container');
	if (indicator && container) {
		const isWhite = currentPlayer === 'w';
		const label = isWhite ? 'White' : 'Black';

		indicator.classList.remove('text-stone-900', 'text-gray-200');
		indicator.classList.add(isWhite ? 'text-stone-900' : 'text-gray-200');

		container.classList.remove('bg-yellow-50', 'bg-amber-700');
		container.classList.add(isWhite ? 'bg-yellow-50' : 'bg-amber-700');

		indicator.textContent = customText ?? `${label} to Move`;
	}
}

function updateCheckVisuals(isWhiteInCheck: boolean, isBlackInCheck: boolean): void {
	const checkClasses = [
		'ring-4',
		'ring-red-500',
		'shadow-[0_0_20px_rgba(239,68,68,0.8)]',
		'animate-pulse',
	];

	document.querySelectorAll('[data-row]').forEach((el) => {
		el.classList.remove(...checkClasses);
	});

	const checks: Array<{ inCheck: boolean; kingCode: string }> = [
		{ inCheck: isWhiteInCheck, kingCode: 'wk' },
		{ inCheck: isBlackInCheck, kingCode: 'bk' },
	];

	for (const { inCheck, kingCode } of checks) {
		if (!inCheck) continue;
		const kingEntry = Object.entries(boardState).find(([, piece]) => piece === kingCode);
		if (kingEntry) {
			document.getElementById(kingEntry[0])?.classList.add(...checkClasses);
		}
	}
}

// === Piece Promotion ===

function isPromotionMove(pieceCode: string | null, toId: string): boolean {
	if (!pieceCode || pieceCode.charAt(1) !== 'p') return false;
	const color = pieceCode.charAt(0);
	const rank = toId.charAt(1);
	return (color === 'w' && rank === '8') || (color === 'b' && rank === '1');
}

function promptPromotionPiece(color: 'w' | 'b'): Promise<PromotionPiece | null> {
	return new Promise((resolve) => {
		const modal = document.getElementById('promotion-modal');
		const choicesContainer = document.getElementById('promotion-choices');
		if (!modal || !choicesContainer) {
			resolve('q');
			return;
		}

		const options: PromotionPiece[] = ['q', 'r', 'b', 'n'];
		choicesContainer.innerHTML = '';

		const closeModal = (choice: PromotionPiece | null) => {
			modal.classList.add('hidden');
			choicesContainer.innerHTML = '';
			resolve(choice);
		};

		for (const promoType of options) {
			const code = `${color}${promoType}`;
			const btn = document.createElement('button');
			btn.type = 'button';
			btn.className =
				'w-16 h-16 flex items-center justify-center bg-yellow-50 rounded-md hover:ring-2 hover:ring-blue-400 cursor-pointer';

			const img = document.createElement('img');
			img.src = pieceSVGMap[code];
			img.alt = code;
			img.className = 'w-12 h-12 object-contain';
			btn.appendChild(img);

			btn.addEventListener('click', () => closeModal(promoType));
			choicesContainer.appendChild(btn);
		}

		modal.classList.remove('hidden');
	});
}

// === Backend Communication ===

function applyOptimisticMove(
	fromId: string,
	toId: string,
	movingPiece: string,
	movingColor: 'w' | 'b',
	promotion?: PromotionPiece
): void {
	boardState[fromId] = null;

	// Standard destination squares: g1/c1 for White, g8/c8 for Black
	if (movingPiece === 'wk' && fromId === 'e1' && toId === 'g1') {
		boardState['g1'] = 'wk';
		boardState['f1'] = boardState['h1'] ?? null;
		boardState['h1'] = null;
	} else if (movingPiece === 'wk' && fromId === 'e1' && toId === 'c1') {
		boardState['c1'] = 'wk';
		boardState['d1'] = boardState['a1'] ?? null;
		boardState['a1'] = null;
	} else if (movingPiece === 'bk' && fromId === 'e8' && toId === 'g8') {
		boardState['g8'] = 'bk';
		boardState['f8'] = boardState['h8'] ?? null;
		boardState['h8'] = null;
	} else if (movingPiece === 'bk' && fromId === 'e8' && toId === 'c8') {
		boardState['c8'] = 'bk';
		boardState['d8'] = boardState['a8'] ?? null;
		boardState['a8'] = null;
	} else if (promotion && movingPiece.charAt(1) === 'p') {
		boardState[toId] = `${movingColor}${promotion}`;
	} else {
		boardState[toId] = movingPiece;
	}
}

async function submitMoveToBackend(
	fromId: string,
	toId: string,
	promotion?: PromotionPiece
): Promise<void> {
	if (isRequestInFlight) return;
	isRequestInFlight = true;

	const previousBoardState = { ...boardState };
	const previousCastlingRights = { ...castlingRights };
	const previousPlayer = currentPlayer;
	const movingColor = currentPlayer;
	const movingPiece = boardState[fromId] ?? null;

	if (movingPiece) {
		applyOptimisticMove(fromId, toId, movingPiece, movingColor, promotion);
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
					promotion,
					boardState: previousBoardState,
					castlingRights: previousCastlingRights,
				}),
			}),
			sleep(800),
		]);

		if (!response.ok) {
			throw new Error(`HTTP error! Status: ${response.status}`);
		}

		const result: MoveResponse = await response.json();

		if (result.valid === false) {
			console.log(result.message || `Illegal move: ${fromId} -> ${toId}`);
			boardState = previousBoardState;
			castlingRights = previousCastlingRights;
			currentPlayer = previousPlayer;
			syncBoardDOM();
			updateTurnIndicator();
			return;
		}

		if (result.boardState) {
			boardState = result.boardState;
			syncBoardDOM();
		}

		if (result.castlingRights) {
			castlingRights = result.castlingRights;
		}

		if (result.currentPlayer) {
			currentPlayer = result.currentPlayer;
		}

		updateTurnIndicator();
		updateCheckVisuals(Boolean(result.isWhiteInCheck), Boolean(result.isBlackInCheck));

		if (result.status) {
			console.log(`Game status: ${result.status}`);
		}
	} catch (error) {
		console.error('Failed to communicate with backend:', error);
		boardState = previousBoardState;
		castlingRights = previousCastlingRights;
		currentPlayer = previousPlayer;
		syncBoardDOM();
		updateTurnIndicator();
	} finally {
		isRequestInFlight = false;
	}
}

// === Click Handling ===

async function handleSquareClick(event: Event): Promise<void> {
	if (isRequestInFlight) return;

	const clickedElement = event.target as HTMLElement | null;
	const square = clickedElement?.closest('[data-row]') as HTMLElement | null;
	if (!square) return;

	if (selectedSquare) {
		if (selectedSquare.id === square.id) {
			clearSelection();
			return;
		}

		const fromSquareId = selectedSquare.id;
		const toSquareId = square.id;
		const selectedPiece = boardState[fromSquareId] ?? null;

		clearSelection();

		if (isPromotionMove(selectedPiece, toSquareId)) {
			const promoColor = (selectedPiece?.charAt(0) === 'b' ? 'b' : 'w') as 'w' | 'b';
			const chosenPromotion = await promptPromotionPiece(promoColor);
			if (!chosenPromotion) return;
			await submitMoveToBackend(fromSquareId, toSquareId, chosenPromotion);
			return;
		}

		await submitMoveToBackend(fromSquareId, toSquareId);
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
		board.addEventListener('click', (event) => {
			void handleSquareClick(event);
		});
	}
});