"""
Chess Logic Module - Pure game rules, no networking
This handles piece movement validation, board state, and game rules
"""

class ChessBoard:
    """Represents an 8x8 chess board with piece positions"""
    
    def __init__(self):
        self.board = self._init_board()
        self.move_history = []
        self.white_to_move = True
        self.castling_rights = {'white': {'kingside': True, 'queenside': True},
                                'black': {'kingside': True, 'queenside': True}}
        self.en_passant_target = None
        
    def _init_board(self):
        """Set up starting position: rank 0 = black, rank 7 = white"""
        board = [[None for _ in range(8)] for _ in range(8)]
        
        # Place black pieces (rank 0, 1) - displayed at top
        board[0] = ['r', 'n', 'b', 'q', 'k', 'b', 'n', 'r']  # Rank 8
        board[1] = ['p', 'p', 'p', 'p', 'p', 'p', 'p', 'p']  # Pawns rank 7
        
        # Place white pieces (rank 6, 7) - displayed at bottom
        board[6] = ['P', 'P', 'P', 'P', 'P', 'P', 'P', 'P']  # Pawns rank 2
        board[7] = ['R', 'N', 'B', 'Q', 'K', 'B', 'N', 'R']  # Rank 1
        
        return board
    
    def pos_to_coords(self, pos_str):
        """Convert 'e2' notation to (row, col). Returns None if invalid."""
        if len(pos_str) != 2:
            return None
        col = ord(pos_str[0].lower()) - ord('a')  # a-h → 0-7
        row = 8 - int(pos_str[1])  # 8-1 notation → 0-7 array indices
        
        if 0 <= col < 8 and 0 <= row < 8:
            return (row, col)
        return None
    
    def coords_to_pos(self, row, col):
        """Convert (row, col) back to 'e2' notation"""
        return chr(col + ord('a')) + str(8 - row)
    
    def get_piece(self, row, col):
        """Safely get piece at position"""
        if 0 <= row < 8 and 0 <= col < 8:
            return self.board[row][col]
        return None
    
    def is_white_piece(self, piece):
        """Check if piece belongs to white (uppercase)"""
        return piece and piece.isupper()
    
    def is_black_piece(self, piece):
        """Check if piece belongs to black (lowercase)"""
        return piece and piece.islower()
    
    def is_enemy(self, piece, is_white_moving):
        """Check if piece is an opponent"""
        if not piece:
            return False
        return (is_white_moving and self.is_black_piece(piece) or
                not is_white_moving and self.is_white_piece(piece))
    
    def is_friendly(self, piece, is_white_moving):
        """Check if piece is your own"""
        if not piece:
            return False
        return (is_white_moving and self.is_white_piece(piece) or
                not is_white_moving and self.is_black_piece(piece))
    
    def get_valid_moves(self, from_pos, is_white_moving):
        """Return list of valid destination positions for a piece"""
        piece = self.get_piece(from_pos[0], from_pos[1])
        
        if not piece:
            return []
        
        if self.is_friendly(piece, is_white_moving):
            piece_type = piece.upper()
            if piece_type == 'P':
                return self._get_pawn_moves(from_pos, is_white_moving)
            elif piece_type == 'N':
                return self._get_knight_moves(from_pos, is_white_moving)
            elif piece_type == 'B':
                return self._get_bishop_moves(from_pos, is_white_moving)
            elif piece_type == 'R':
                return self._get_rook_moves(from_pos, is_white_moving)
            elif piece_type == 'Q':
                return self._get_queen_moves(from_pos, is_white_moving)
            elif piece_type == 'K':
                return self._get_king_moves(from_pos, is_white_moving)
        
        return []
    
    def _get_pawn_moves(self, pos, is_white_moving):
        """Pawn: forward 1 (or 2 from start), capture diagonally"""
        moves = []
        row, col = pos
        # White pawns start at row 6, move toward row 0 (direction = -1)
        # Black pawns start at row 1, move toward row 7 (direction = +1)
        direction = -1 if is_white_moving else 1
        start_row = 6 if is_white_moving else 1
        
        # Move forward 1
        new_row = row + direction
        if 0 <= new_row < 8 and not self.get_piece(new_row, col):
            moves.append((new_row, col))
            
            # Move forward 2 from starting position (only if 1 square ahead is clear)
            if row == start_row:
                new_row_2 = row + 2 * direction
                if 0 <= new_row_2 < 8 and not self.get_piece(new_row_2, col):
                    moves.append((new_row_2, col))
        
        # Capture diagonally
        for dcol in [-1, 1]:
            new_col = col + dcol
            new_row = row + direction
            if 0 <= new_row < 8 and 0 <= new_col < 8:
                target = self.get_piece(new_row, new_col)
                if self.is_enemy(target, is_white_moving):
                    moves.append((new_row, new_col))
                # En passant (simplified)
                elif self.en_passant_target == (new_row, new_col):
                    moves.append((new_row, new_col))
        
        return moves
    
    def _get_knight_moves(self, pos, is_white_moving):
        """Knight: L-shaped moves"""
        moves = []
        row, col = pos
        for dr, dc in [(-2,-1), (-2,1), (-1,-2), (-1,2), (1,-2), (1,2), (2,-1), (2,1)]:
            new_row, new_col = row + dr, col + dc
            if 0 <= new_row < 8 and 0 <= new_col < 8:
                target = self.get_piece(new_row, new_col)
                if target is None or self.is_enemy(target, is_white_moving):
                    moves.append((new_row, new_col))
        return moves
    
    def _get_sliding_moves(self, pos, is_white_moving, directions):
        """Helper for bishop, rook, queen (pieces that slide)"""
        moves = []
        row, col = pos
        for dr, dc in directions:
            new_row, new_col = row + dr, col + dc
            while 0 <= new_row < 8 and 0 <= new_col < 8:
                target = self.get_piece(new_row, new_col)
                if target is None:
                    moves.append((new_row, new_col))
                elif self.is_enemy(target, is_white_moving):
                    moves.append((new_row, new_col))
                    break
                else:  # Friendly piece
                    break
                new_row += dr
                new_col += dc
        return moves
    
    def _get_bishop_moves(self, pos, is_white_moving):
        """Bishop: diagonals"""
        return self._get_sliding_moves(pos, is_white_moving, 
                                      [(-1,-1), (-1,1), (1,-1), (1,1)])
    
    def _get_rook_moves(self, pos, is_white_moving):
        """Rook: straight lines"""
        return self._get_sliding_moves(pos, is_white_moving,
                                      [(-1,0), (1,0), (0,-1), (0,1)])
    
    def _get_queen_moves(self, pos, is_white_moving):
        """Queen: combination of bishop + rook"""
        return self._get_sliding_moves(pos, is_white_moving,
                                      [(-1,-1), (-1,0), (-1,1), (0,-1), 
                                       (0,1), (1,-1), (1,0), (1,1)])
    
    def _get_king_moves(self, pos, is_white_moving):
        """King: one square in any direction"""
        moves = []
        row, col = pos
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0:
                    continue
                new_row, new_col = row + dr, col + dc
                if 0 <= new_row < 8 and 0 <= new_col < 8:
                    target = self.get_piece(new_row, new_col)
                    if target is None or self.is_enemy(target, is_white_moving):
                        moves.append((new_row, new_col))
        return moves
    
    def make_move(self, from_pos_str, to_pos_str):
        """Execute a move. Returns (success, message)"""
        from_pos = self.pos_to_coords(from_pos_str)
        to_pos = self.pos_to_coords(to_pos_str)
        
        if not from_pos or not to_pos:
            return False, "Invalid position notation"
        
        piece = self.get_piece(from_pos[0], from_pos[1])
        
        if not piece:
            return False, "No piece at source"
        
        if not self.is_friendly(piece, self.white_to_move):
            return False, "Not your piece"
        
        valid_moves = self.get_valid_moves(from_pos, self.white_to_move)
        
        if to_pos not in valid_moves:
            return False, f"Invalid move. Valid: {[self.coords_to_pos(r, c) for r, c in valid_moves]}"
        
        # Execute move
        self.board[to_pos[0]][to_pos[1]] = piece
        self.board[from_pos[0]][from_pos[1]] = None
        self.move_history.append((from_pos_str, to_pos_str))
        self.white_to_move = not self.white_to_move
        
        return True, f"{from_pos_str} → {to_pos_str}"
    
    def display(self):
        """Print the board in a readable format"""
        print("\n    a b c d e f g h")
        for i in range(8):
            row_num = 8 - i
            print(f"{row_num}   ", end="")
            for j in range(8):
                piece = self.board[i][j]
                print(f"{piece if piece else '.'} ", end="")
            print(f"  {row_num}")
        print("    a b c d e f g h\n")
    
    def to_dict(self):
        """Serialize board state for network transmission"""
        return {
            'board': [[p for p in row] for row in self.board],
            'white_to_move': self.white_to_move,
            'move_history': self.move_history,
        }
    
    def from_dict(self, data):
        """Deserialize board state from network"""
        self.board = data['board']
        self.white_to_move = data['white_to_move']
        self.move_history = data['move_history']