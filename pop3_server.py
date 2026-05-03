#!/usr/bin/env python3

# Simple POP3 Server implementation based on RFC 1939.
# Handles: USER, PASS, LIST, STAT, RETR, DELE, RSET, and QUIT commands.
# Retrieves messages from the shared mailbox.


import socket
import sys
from mailbox import get_mailbox


class POP3Server:
    def __init__(self, host='localhost', port=1110):
        self.host = host
        self.port = port
        self.server_socket = None
        self.client_socket = None
        self.client_address = None
        self.mailbox = get_mailbox()
        
    # Start the POP3 server and listen for incoming connections.
    def start(self):
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(1)
        print(f"POP3 Server listening on {self.host}:{self.port}")
        
        try:
            while True:
                print(f"\nWaiting for connections...")
                self.client_socket, self.client_address = self.server_socket.accept()
                print(f"Client connected from {self.client_address[0]}:{self.client_address[1]}")
                self.handle_client()
        except KeyboardInterrupt:
            print("\nShutting down server...")
        finally:
            self.shutdown()
    
    # Shutdown the server and close all sockets.
    def shutdown(self):
        if self.client_socket:
            self.client_socket.close()
        if self.server_socket:
            self.server_socket.close()
        print("Server stopped.")
    
    # Send a response to the client with +OK or -ERR status.
    def send_response(self, ok, message):
        prefix = "+OK" if ok else "-ERR"
        response = f"{prefix} {message}\r\n"
        self.client_socket.sendall(response.encode())
        print(f">>> {prefix} {message}")
    
    # Send a multiline response to the client, ending with a single dot on a line.
    def send_multiline_response(self, lines):
        for line in lines:
            self.client_socket.sendall(f"{line}\r\n".encode())
        # Send terminator
        self.client_socket.sendall(b".\r\n")
        print(f">>> (multiline response with {len(lines)} lines)")
    
    # Receive and parse a command from the client.
    def recv_command(self):
        try:
            data = self.client_socket.recv(1024).decode().strip()
            if data:
                print(f"<<< {data}")
                parts = data.split(None, 1)
                cmd = parts[0].upper()
                args = parts[1] if len(parts) > 1 else ""
                return [cmd, args]
            return None
        except:
            return None
    
    # Handle a client connection and process POP3 commands.
    def handle_client(self):
        # Send greeting
        self.send_response(True, f"{self.host} POP3 server ready")
        
        user = None
        authenticated = False
        deleted_messages = set()
        
        while True:
            command = self.recv_command()
            
            if not command:
                break
            
            cmd = command[0]
            args = command[1] if len(command) > 1 else ""
            
            # USER command
            if cmd == "USER":
                if args:
                    # Normalize and store username immediately
                    try:
                        normalized = self.mailbox.normalize_email(args)
                    except Exception:
                        normalized = args
                    user = normalized
                    self.send_response(True, f"User {user} accepted")
                else:
                    self.send_response(False, "Invalid user")
            
            # PASS command
            elif cmd == "PASS":
                if not user:
                    self.send_response(False, "No user specified")
                else:
                    # PASSWORD FEATURE DISABLED - Accept any password
                    # if self.mailbox.authenticate_user(user, args):
                    authenticated = True
                    deleted_messages = set()
                    self.send_response(True, "Mailbox locked and ready")
                    # else:
                    #     self.send_response(False, "Invalid password")
            
            # STAT command
            elif cmd == "STAT":
                if not authenticated:
                    self.send_response(False, "Not authenticated")
                else:
                    stats = self.mailbox.get_mailbox_stats(user)
                    if stats:
                        self.send_response(True, f"{stats['count']} {stats['size']}")
                    else:
                        self.send_response(False, "Mailbox not found")
            
            # LIST command
            elif cmd == "LIST":
                if not authenticated:
                    self.send_response(False, "Not authenticated")
                else:
                    messages = self.mailbox.get_messages(user)
                    if messages is not None:
                        print(f"Listing messages for: {user} (found {len(messages)})")
                        self.send_response(True, f"{len(messages)} messages")
                        lines = []
                        for msg in messages:
                            msg_id = msg['id']
                            if msg_id not in deleted_messages:
                                msg_size = len(msg['body']) + len(msg.get('subject', '')) + len(msg.get('from', ''))
                                lines.append(f"{msg_id} {msg_size}")
                        self.send_multiline_response(lines)
                    else:
                        self.send_response(False, "Mailbox not found")
            
            # RETR command
            elif cmd == "RETR":
                if not authenticated:
                    self.send_response(False, "Not authenticated")
                elif not args:
                    self.send_response(False, "Invalid message number")
                else:
                    try:
                        msg_id = int(args)
                        if msg_id in deleted_messages:
                            self.send_response(False, "Message deleted")
                        else:
                            print(f"Retrieving message {msg_id} for user: {user}")
                            message = self.mailbox.get_message(user, msg_id)
                            if message:
                                msg_size = len(message['body']) + len(message.get('subject', ''))
                                self.send_response(True, f"{msg_size} octets")
                                
                                lines = []
                                lines.append(f"Subject: {message.get('subject', 'No Subject')}")
                                lines.append(f"From: {message.get('from', '')}")
                                lines.append(f"To: {message.get('to', '')}")
                                lines.append(f"Date: {message.get('timestamp', '')}")
                                lines.append("")
                                lines.append(message.get('body', ''))
                                
                                self.send_multiline_response(lines)
                            else:
                                self.send_response(False, "Message not found")
                    except ValueError:
                        self.send_response(False, "Invalid message number")
            
            # DELE command
            elif cmd == "DELE":
                if not authenticated:
                    self.send_response(False, "Not authenticated")
                elif not args:
                    self.send_response(False, "Invalid message number")
                else:
                    try:
                        msg_id = int(args)
                        message = self.mailbox.get_message(user, msg_id)
                        if message:
                            deleted_messages.add(msg_id)
                            self.send_response(True, "Message marked for deletion")
                        else:
                            self.send_response(False, "Message not found")
                    except ValueError:
                        self.send_response(False, "Invalid message number")
            
            # RSET command
            elif cmd == "RSET":
                if not authenticated:
                    self.send_response(False, "Not authenticated")
                else:
                    deleted_messages.clear()
                    self.send_response(True, "Deletion marks removed")
            
            # QUIT command
            elif cmd == "QUIT":
                if authenticated:
                    # Permanently delete marked messages
                    for msg_id in deleted_messages:
                        try:
                            self.mailbox.delete_message(user, msg_id)
                        except:
                            pass
                
                self.send_response(True, "Server signing off")
                break
            
            # Unknown command
            else:
                self.send_response(False, "Unknown command")
        
        self.client_socket.close()
        print(f"Client {self.client_address[0]}:{self.client_address[1]} disconnected")


if __name__ == "__main__":
    server = POP3Server(host='localhost', port=1110)
    server.start()
