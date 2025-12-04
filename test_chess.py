"""
Chess Logic Tests - Verify all piece movements and game rules
Run with: python -m pytest test_chess.py -v
(or just: python test_chess.py)
"""

from chess_logic import ChessBoard

def test_initial_board():
    """Test board initializes correctly"""
    board = ChessBoard()
    
    # Debug: Print actual board
    print("\nDEBUG - Actual board state:")
    for i in range(8):
        print(f"  Row {i}: {board.board[i]}")
    
    # White starts at rank 7 (bottom, row 7)
    assert board.board[7][0] == 'R', f"Expected R at [7][0], got {board.board[7][0]}"
    assert board.board[7][4] == 'K', f"Expected K at [7][4], got {board.board[7][4]}"
    # Black starts at rank 0 (top, row 0)
    assert board.board[0][0] == 'r', f"Expected r at [0][0], got {board.board[0][0]}"
    assert board.board[0][4] == 'k', f"Expected k at [0][4], got {board.board[0][4]}"
    # White pawns at rank 6 (row 6)
    assert board.board[6][0] == 'P', f"Expected P at [6][0], got {board.board[6][0]}"
    # Black pawns at rank 1 (row 1)
    assert board.board[1][0] == 'p', f"Expected p at [1][0], got {board.board[1][0]}"
    print("✓ Initial board setup correct")

def test_position_notation():
    """Test notation conversion (e2 <→> array coords)"""
    board = ChessBoard()
    # e2 should be row 6, col 4
    pos = board.pos_to_coords('e2')
    assert pos == (6, 4), f"Expected (6,4), got {pos}"
    
    # And back
    notation = board.coords_to_pos(6, 4)
    assert notation == 'e2', f"Expected 'e2', got {notation}"
    print("✓ Position notation works")

def test_pawn_moves():
    """Test pawn movement"""
    board = ChessBoard()
    
    # e2 in chess notation = column 4, rank 2
    # rank 2 = row 6 (since 8 - 2 = 6)
    e2_coords = board.pos_to_coords('e2')
    print(f"\nDEBUG - e2 coordinates: {e2_coords}")
    
    if e2_coords:
        row, col = e2_coords
        piece_at_e2 = board.get_piece(row, col)
        print(f"DEBUG - Piece at e2 {e2_coords}: {piece_at_e2}")
        
        # Get valid moves for white pawn at e2
        moves = board.get_valid_moves(e2_coords, is_white_moving=True)
        print(f"DEBUG - Valid moves from e2: {[board.coords_to_pos(r, c) for r, c in moves]}")
    
    moves = board.get_valid_moves((6, 4), is_white_moving=True)
    assert (5, 4) in moves, f"Pawn should move e2→e3, got moves: {[(r, c) for r, c in moves]}"
    assert (4, 4) in moves, "Pawn should move e2→e4 (first move)"
    print("✓ Pawn moves correct")

def test_knight_moves():
    """Test knight movement (L-shapes)"""
    board = ChessBoard()
    
    # White knight at b1 should move to a3, c3
    moves = board.get_valid_moves((7, 1), is_white_moving=True)
    assert (5, 0) in moves, "Knight should reach a3"
    assert (5, 2) in moves, "Knight should reach c3"
    print("✓ Knight moves correct")

def test_simple_move_execution():
    """Test making a valid move"""
    board = ChessBoard()
    
    # Move white pawn e2→e4
    success, msg = board.make_move('e2', 'e4')
    assert success, f"Move should succeed: {msg}"
    assert board.board[4][4] == 'P', "Pawn should be at e4"
    assert board.board[6][4] is None, "e2 should be empty"
    assert not board.white_to_move, "Should be black's turn now"
    print("✓ Move execution works")

def test_invalid_move():
    """Test rejecting invalid moves"""
    board = ChessBoard()
    
    # Try to move a pawn backwards
    success, msg = board.make_move('e2', 'e1')
    assert not success, "Backward pawn move should fail"
    
    # Try to move opponent's piece
    board.white_to_move = False
    success, msg = board.make_move('e2', 'e3')
    assert not success, "Should not move white pawn on black's turn"
    print("✓ Invalid move rejection works")

def test_piece_capture():
    """Test capturing opponent pieces"""
    board = ChessBoard()
    
    # Set up a capture scenario
    board.board[4][4] = None  # Clear e4
    board.board[4][4] = 'P'   # Put white pawn on e4
    board.board[3][5] = 'p'   # Put black pawn on f5 (would be attacked)
    board.white_to_move = True
    
    # White pawn should be able to capture at f5
    moves = board.get_valid_moves((4, 4), is_white_moving=True)
    assert (3, 5) in moves, "Pawn should capture diagonally"
    print("✓ Piece capture works")

def test_move_history():
    """Test move history tracking"""
    board = ChessBoard()
    
    board.make_move('e2', 'e4')
    board.make_move('e7', 'e5')
    
    assert len(board.move_history) == 2, "Should have 2 moves recorded"
    assert board.move_history[0] == ('e2', 'e4'), "First move wrong"
    assert board.move_history[1] == ('e7', 'e5'), "Second move wrong"
    print("✓ Move history tracking works")

def test_turn_alternation():
    """Test turn switching"""
    board = ChessBoard()
    assert board.white_to_move, "White should move first"
    
    board.make_move('e2', 'e4')
    assert not board.white_to_move, "Should be black's turn"
    
    board.make_move('e7', 'e5')
    assert board.white_to_move, "Should be white's turn again"
    print("✓ Turn alternation works")

def test_serialization():
    """Test board state serialization for network"""
    board = ChessBoard()
    board.make_move('e2', 'e4')
    
    # Serialize
    data = board.to_dict()
    assert 'board' in data, "Should have board data"
    assert 'white_to_move' in data, "Should have turn info"
    assert 'move_history' in data, "Should have move history"
    
    # Deserialize into new board
    board2 = ChessBoard()
    board2.from_dict(data)
    assert board2.board[4][4] == 'P', "Deserialized board should have pawn at e4"
    assert not board2.white_to_move, "Deserialized turn should be black"
    print("✓ Serialization/deserialization works")

def run_all_tests():
    """Run all tests"""
    print("Running Chess Logic Tests...\n")
    
    tests = [
        test_initial_board,
        test_position_notation,
        test_pawn_moves,
        test_knight_moves,
        test_simple_move_execution,
        test_invalid_move,
        test_piece_capture,
        test_move_history,
        test_turn_alternation,
        test_serialization,
    ]
    
    failed = 0
    for test in tests:
        try:
            test()
        except AssertionError as e:
            print(f"✗ {test.__name__} FAILED: {e}")
            failed += 1
        except Exception as e:
            print(f"✗ {test.__name__} ERROR: {e}")
            failed += 1
    
    print(f"\n{'='*50}")
    print(f"Results: {len(tests) - failed}/{len(tests)} passed")
    if failed == 0:
        print("✓ All tests passed!")
    else:
        print(f"✗ {failed} test(s) failed")
    print(f"{'='*50}")

if __name__ == '__main__':
    run_all_tests()