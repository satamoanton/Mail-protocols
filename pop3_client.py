#!/usr/bin/env python3

# Simple POP3 Client implementation based on RFC 1939.
# Handles: USER, PASS, LIST, STAT, RETR, DELE, RSET, and QUIT commands.


import socket
import sys


class POP3Client:
    def __init__(self, host='localhost', port=1110):
        self.host = host
        self.port = port
        self.socket = None
        self.authenticated = False
        self.messages = {}
    
    # Connect to the POP3 server and receive the greeting message.
    def connect(self):
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            print(f"Connected to {self.host}:{self.port}")
            
            # Receive greeting
            response = self.recv_response()
            if response:
                print(f"Server: {response}\n")
            return True
        except Exception as e:
            print(f"Error connecting to server: {e}")
            return False
    
    # Send a command to the server.
    def send_command(self, command):
        try:
            self.socket.sendall(f"{command}\r\n".encode())
            print(f"Client: {command}")
            response = self.recv_response()
            if response:
                print(f"Server: {response}\n")
            return response
        except Exception as e:
            print(f"Error sending command: {e}")
            return None
        
    # Receive a response from the server.
    def recv_response(self):
        try:
            data = self.socket.recv(4096).decode().strip()
            return data if data else None
        except:
            return None
    
    # Receive a multiline response from the server (for LIST, RETR, etc.).
    def recv_multiline_response(self):
        try:
            lines = []
            while True:
                data = self.socket.recv(4096).decode()
                if not data:
                    break
                
                # Process line by line
                for line in data.split('\r\n'):
                    if line == '.':
                        # End of multiline response
                        return lines
                    elif line:
                        lines.append(line)
        except:
            pass
        return lines
    
    # Send USER command to authenticate with username.
    def user(self, username):
        response = self.send_command(f"USER {username}")
        if response and response.startswith('+OK'):
            return True
        return False
    
    # Send PASS command to authenticate with password.
    def passwd(self, password):
        # PASSWORD FEATURE DISABLED - Password not verified
        response = self.send_command(f"PASS {password}")
        if response and response.startswith('+OK'):
            self.authenticated = True
            return True
        return False
    
    # Send STAT command to get mailbox status (message count and total size).
    def stat(self):
        if not self.authenticated:
            print("Error: Not authenticated\n")
            return None
        
        response = self.send_command("STAT")
        if response and response.startswith('+OK'):
            # Parse response format: +OK number_of_messages total_size
            parts = response.split()
            if len(parts) >= 3:
                num_messages = int(parts[1])
                total_size = int(parts[2])
                print(f"Mailbox contains {num_messages} messages, total size: {total_size} bytes\n")
                return {'messages': num_messages, 'size': total_size}
        return None
    
    # Send LIST command to list all messages with their sizes.
    def list_messages(self):
        if not self.authenticated:
            print("Error: Not authenticated\n")
            return None
        
        self.socket.sendall(b"LIST\r\n")
        print("Client: LIST")
        
        try:
            # Receive first line
            first_response = self.socket.recv(1024).decode()
            print(f"Server: {first_response.split(chr(13))[0]}")
            
            if not first_response.startswith('+OK'):
                return None
            
            # Receive multiline response
            lines = []
            remaining = first_response
            
            while True:
                # Process what we have so far
                for line in remaining.split('\r\n'):
                    line = line.strip()
                    if line == '.':
                        print()
                        return lines
                    elif line and line != '+OK':
                        lines.append(line)
                        if line:
                            print(f"  {line}")
                
                # Receive more data
                remaining = self.socket.recv(4096).decode()
                if not remaining:
                    break
        except Exception as e:
            print(f"Error: {e}\n")
            return None
    
    # Send RETR command to retrieve a specific message.
    def retr(self, message_num):
        if not self.authenticated:
            print("Error: Not authenticated\n")
            return None
        
        self.socket.sendall(f"RETR {message_num}\r\n".encode())
        print(f"Client: RETR {message_num}")
        
        try:
            # Receive first line
            first_response = self.socket.recv(1024).decode()
            first_line = first_response.split('\n')[0].strip()
            print(f"Server: {first_line}\n")
            
            if not first_response.startswith('+OK'):
                return None
            
            # Receive multiline response
            message_lines = []
            all_data = first_response
            
            # Keep receiving until we get the terminator line "."
            while True:
                # Process all complete lines we have so far
                for line in all_data.split('\r\n'):
                    line = line.rstrip('\r').rstrip('\n')
                    if line == '.':
                        print()
                        return message_lines
                    elif line and not line.startswith('+OK'):
                        message_lines.append(line)
                        print(line)
                
                # Try to receive more data
                try:
                    more_data = self.socket.recv(4096).decode()
                    if not more_data:
                        # Connection closed before terminator
                        print()
                        return message_lines if message_lines else None
                    all_data = more_data
                except:
                    print()
                    return message_lines if message_lines else None
        except Exception as e:
            print(f"Error: {e}\n")
            return None
    
    # Send DELE command to mark a message for deletion.
    def dele(self, message_num):
        if not self.authenticated:
            print("Error: Not authenticated\n")
            return False
        
        response = self.send_command(f"DELE {message_num}")
        if response and response.startswith('+OK'):
            return True
        return False
    
    # Send RSET command to undo any DELE commands.
    def rset(self):
        if not self.authenticated:
            print("Error: Not authenticated\n")
            return False
        
        response = self.send_command("RSET")
        if response and response.startswith('+OK'):
            return True
        return False
    
    # Send QUIT command to end the session.
    def quit(self):
        response = self.send_command("QUIT")
        return response and response.startswith('+OK')
    
    # Close the connection.
    def close(self):
        if self.socket:
            self.socket.close()
            print("Connection closed.")
    
    # Interactive mode for manual POP3 commands.
    def interactive_mode(self):
        print("\n=== POP3 Client Interactive Mode ===")
        print("Type POP3 commands (USER, PASS, LIST, STAT, RETR, DELE, RSET, QUIT, etc.)")
        print("Type 'exit' to quit, 'help' for commands\n")
        
        while True:
            try:
                cmd = input("POP3> ").strip()
                
                if not cmd:
                    continue
                
                if cmd.lower() == 'exit':
                    break
                
                if cmd.lower() == 'help':
                    print("\nAvailable commands:")
                    print("  USER <username>     - Authenticate with username")
                    print("  PASS <password>     - Authenticate with password")
                    print("  STAT                - Get mailbox status")
                    print("  LIST                - List all messages")
                    print("  RETR <message_num>  - Retrieve a message")
                    print("  DELE <message_num>  - Delete a message")
                    print("  RSET                - Undo deleted messages")
                    print("  QUIT                - Close connection")
                    print("  exit                - Exit client")
                    print()
                    continue
                
                parts = cmd.split(None, 1)
                command = parts[0].upper()
                args = parts[1] if len(parts) > 1 else ""
                
                if command == 'USER':
                    if args:
                        self.user(args)
                    else:
                        print("Usage: USER <username>\n")
                
                elif command == 'PASS':
                    if args:
                        self.passwd(args)
                    else:
                        print("Usage: PASS <password>\n")
                
                elif command == 'STAT':
                    self.stat()
                
                elif command == 'LIST':
                    self.list_messages()
                
                elif command == 'RETR':
                    if args:
                        self.retr(args)
                    else:
                        print("Usage: RETR <message_number>\n")
                
                elif command == 'DELE':
                    if args:
                        self.dele(args)
                    else:
                        print("Usage: DELE <message_number>\n")
                
                elif command == 'RSET':
                    self.rset()
                
                elif command == 'QUIT':
                    self.quit()
                    break
                
                else:
                    print(f"Unknown command: {command}\n")
            
            except KeyboardInterrupt:
                print("\nExiting...")
                break
            except Exception as e:
                print(f"Error: {e}\n")


def run_demo():
    """Run a demo POP3 session."""
    client = POP3Client()
    
    if not client.connect():
        return
    
    print("=== Demo POP3 Session ===\n")
    
    # Authentication
    print("Step 1: Authenticate")
    if client.user("testuser@example.com"):
        if client.passwd("password"):
            print("Successfully authenticated!\n")
    
    # Get mailbox status
    print("Step 2: Check mailbox status")
    client.stat()
    
    # List messages
    print("Step 3: List all messages")
    client.list_messages()
    
    # Retrieve first message (if any exist)
    print("Step 4: Retrieve message 1")
    client.retr(1)
    
    # Quit
    print("Step 5: Logout")
    client.quit()
    client.close()


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--demo':
        run_demo()
    else:
        client = POP3Client()
        if client.connect():
            client.interactive_mode()
            client.close()


if __name__ == "__main__":
    main()
