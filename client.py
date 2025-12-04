"""
Chess Client - Player interface for connecting to server and playing
Run this on each player's machine with: python client.py
"""

import socket
import json
import threading
import sys
from chess_logic import ChessBoard

class ChessClient:
    """Client for connecting to chess server"""
    
    def __init__(self, host='localhost', port=5555):
        self.host = host
        self.port = port
        self.socket = None
        self.player_id = None
        self.game_id = None
        self.your_color = None
        self.board = None
        self.running = True
    
    def connect(self):
        """Connect to the server"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            print(f"✓ Connected to server at {self.host}:{self.port}\n")
            
            # Start listener thread
            listener = threading.Thread(target=self.listen_for_messages, daemon=True)
            listener.start()
            
            # Start input loop
            self.input_loop()
        
        except Exception as e:
            print(f"✗ Connection failed: {e}")
        finally:
            self.disconnect()
    
    def send_message(self, message):
        """Send a message to the server"""
        try:
            self.socket.sendall(json.dumps(message).encode() + b'\n')
        except Exception as e:
            print(f"✗ Send error: {e}")
    
    def listen_for_messages(self):
        """Listen for messages from the server (runs in separate thread)"""
        buffer = ""
        try:
            while self.running:
                data = self.socket.recv(1024).decode('utf-8', errors='ignore')
                if not data:
                    break
                
                buffer += data
                lines = buffer.split('\n')
                buffer = lines[-1]  # Keep incomplete line
                
                for line in lines[:-1]:
                    if not line.strip():
                        continue
                    try:
                        message = json.loads(line)
                        self.handle_message(message)
                    except json.JSONDecodeError:
                        print(f"Invalid JSON: {line}")
        
        except Exception as e:
            if self.running:
                print(f"✗ Listen error: {e}")
    
    def handle_message(self, message):
        """Process a message from the server"""
        msg_type = message.get('type')
        
        if msg_type == 'welcome':
            self.player_id = message.get('player_id')
            print(f"→ {message.get('message')}")
            print(f"  Player ID: {self.player_id}\n")
        
        elif msg_type == 'status':
            print(f"→ {message.get('message')}")
        
        elif msg_type == 'game_start':
            self.game_id = message.get('game_id')
            self.your_color = message.get('your_color')
            self.board = ChessBoard()
            print(f"\n{'='*50}")
            print(f"✓ GAME STARTED!")
            print(f"  Game ID: {self.game_id}")
            print(f"  You are: {self.your_color.upper()}")
            print(f"{'='*50}\n")
            self.board.display()
        
        elif msg_type == 'board_update':
            if self.board:
                self.board.from_dict(message.get('board_data'))
                player_turn = 'WHITE' if message.get('white_to_move') else 'BLACK'
                print(f"\n--- Board Update (Turn: {player_turn}) ---")
                self.board.display()
                
                if message.get('white_to_move') and self.your_color == 'white':
                    print("→ Your turn! Enter move (e.g., 'e2 e4'): ", end='', flush=True)
                elif not message.get('white_to_move') and self.your_color == 'black':
                    print("→ Your turn! Enter move (e.g., 'e7 e5'): ", end='', flush=True)
        
        elif msg_type == 'move_success':
            print(f"✓ Move successful: {message.get('move')}")
        
        elif msg_type == 'move_error':
            print(f"✗ Move failed: {message.get('message')}")
            print("→ Your turn! Enter move (e.g., 'e2 e4'): ", end='', flush=True)
        
        elif msg_type == 'error':
            print(f"✗ Error: {message.get('message')}")
    
    def input_loop(self):
        """Read player input and send moves"""
        print("Commands:")
        print("  'move <from> <to>'  - Make a move (e.g., 'move e2 e4')")
        print("  'board'             - Display current board")
        print("  'history'           - Show move history")
        print("  'quit'              - Exit\n")
        
        while self.running:
            try:
                cmd = input("→ ").strip().lower()
                
                if cmd == 'quit' or cmd == 'exit':
                    self.running = False
                    break
                
                elif cmd == 'board':
                    if self.board:
                        self.board.display()
                    else:
                        print("✗ Game not started yet")
                
                elif cmd == 'history':
                    if self.board:
                        if self.board.move_history:
                            print("Move history:", ' '.join(
                                [f"{f}→{t}" for f, t in self.board.move_history]
                            ))
                        else:
                            print("No moves yet")
                    else:
                        print("✗ Game not started yet")
                
                elif cmd.startswith('move '):
                    parts = cmd.split()
                    if len(parts) == 3:
                        from_pos, to_pos = parts[1], parts[2]
                        self.send_message({
                            'type': 'move',
                            'from': from_pos,
                            'to': to_pos
                        })
                    else:
                        print("Usage: move <from> <to>  (e.g., 'move e2 e4')")
                
                else:
                    print("Unknown command. Try 'move e2 e4' or 'help'")
            
            except EOFError:
                self.running = False
                break
            except Exception as e:
                print(f"✗ Error: {e}")
    
    def disconnect(self):
        """Disconnect from server"""
        self.running = False
        if self.socket:
            self.socket.close()
        print("\n✗ Disconnected from server")


if __name__ == '__main__':
    # Parse command line args
    host = sys.argv[1] if len(sys.argv) > 1 else 'localhost'
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 5555
    
    print(f"Chess Client")
    print(f"Connecting to {host}:{port}...\n")
    
    client = ChessClient(host=host, port=port)
    client.connect()