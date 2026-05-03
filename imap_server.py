#!/usr/bin/env python3

# Simple IMAP Server implementation based on RFC 3501.
# Handles: LOGIN, LIST, SELECT, FETCH, and LOGOUT commands.
# Retrieves messages from the shared mailbox.


import socket
import sys
import re
from mailbox import get_mailbox


class IMAPServer:
    def __init__(self, host='localhost', port=1143):
        self.host = host
        self.port = port
        self.server_socket = None
        self.client_socket = None
        self.client_address = None
        self.mailbox = get_mailbox()

    #Start the IMAP server. 
    def start(self):
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(1)
        print(f"IMAP Server listening on {self.host}:{self.port}")
        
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
    
    # Send a tagged response to the client.
    def send_response(self, tag, status, message):
        response = f"{tag} {status} {message}\r\n"
        self.client_socket.sendall(response.encode())
        print(f">>> {tag} {status} {message}")
    
    # Send an untagged response to the client.
    def send_untagged_response(self, content):
        response = f"* {content}\r\n"
        self.client_socket.sendall(response.encode())
        print(f">>> * {content}")
    
    # Receive and parse a command from the client.
    def recv_command(self):
        try:
            data = self.client_socket.recv(1024).decode().strip()
            if data:
                print(f"<<< {data}")
                # Parse: TAG COMMAND [args]
                parts = data.split(None, 2)
                if len(parts) >= 2:
                    tag = parts[0]
                    cmd = parts[1].upper()
                    args = parts[2] if len(parts) > 2 else ""
                    return tag, cmd, args
            return None, None, None
        except:
            return None, None, None
    
    # Parse a string argument that may be quoted or unquoted.
    def parse_string_arg(self, arg_string):
        arg_string = arg_string.strip()
        if arg_string.startswith('"') and arg_string.endswith('"'):
            return arg_string[1:-1]
        return arg_string
    
    # Handle a client connection and process IMAP commands.
    def handle_client(self):
        # Send greeting
        self.send_untagged_response("OK [CAPABILITY IMAP4rev1] IMAP server ready")
        
        authenticated_user = None
        selected_mailbox = None
        
        while True:
            tag, command, args = self.recv_command()
            
            if not tag:
                break
            
            # LOGIN command
            if command == "LOGIN":
                parts = args.split(None, 1)
                if len(parts) >= 2:
                    username = self.parse_string_arg(parts[0])
                    password = self.parse_string_arg(parts[1])
                    
                    # PASSWORD FEATURE DISABLED - Accept any username/password combination
                    # if self.mailbox.authenticate_user(username, password):
                    if True:  # Always authenticate
                        authenticated_user = username
                        self.send_response(tag, "OK", "[CAPABILITY IMAP4rev1] LOGIN completed")
                    # else:
                    #     self.send_response(tag, "NO", "Invalid username or password")
                else:
                    self.send_response(tag, "BAD", "Syntax: LOGIN username password")
            
            # CAPABILITY command
            elif command == "CAPABILITY":
                self.send_untagged_response("CAPABILITY IMAP4rev1")
                self.send_response(tag, "OK", "CAPABILITY completed")
            
            # LIST command
            elif command == "LIST":
                if not authenticated_user:
                    self.send_response(tag, "NO", "Not authenticated")
                else:
                    # For simplicity, just return INBOX
                    self.send_untagged_response('LIST (\\Noselect) "/" ""')
                    self.send_untagged_response('LIST (\\HasNoChildren) "/" "INBOX"')
                    self.send_untagged_response('LIST (\\HasNoChildren) "/" "Sent"')
                    self.send_untagged_response('LIST (\\HasNoChildren) "/" "Drafts"')
                    self.send_response(tag, "OK", "LIST completed")
            
            # SELECT command
            elif command == "SELECT":
                if not authenticated_user:
                    self.send_response(tag, "NO", "Not authenticated")
                else:
                    if args:
                        mailbox_name = self.parse_string_arg(args)
                        
                        # Only allow INBOX for now
                        if mailbox_name.upper() == "INBOX":
                            messages = self.mailbox.get_messages(authenticated_user)
                            selected_mailbox = mailbox_name
                            
                            self.send_untagged_response(f"{len(messages)} EXISTS")
                            self.send_untagged_response("0 RECENT")
                            self.send_untagged_response("[UIDVALIDITY 1] OK")
                            self.send_untagged_response("[UIDNEXT 1] OK")
                            self.send_untagged_response("[PERMANENTFLAGS (\\Seen \\Draft \\Deleted)] OK")
                            self.send_response(tag, "OK", f"[READ-WRITE] SELECT completed")
                        else:
                            self.send_response(tag, "NO", f"Mailbox '{mailbox_name}' does not exist")
                    else:
                        self.send_response(tag, "BAD", "Syntax: SELECT mailbox_name")
            
            # FETCH command
            elif command == "FETCH":
                if not authenticated_user:
                    self.send_response(tag, "NO", "Not authenticated")
                elif not selected_mailbox:
                    self.send_response(tag, "NO", "No mailbox selected")
                else:
                    # Parse message range and what to fetch
                    parts = args.split(None, 1)
                    if len(parts) >= 1:
                        msg_range = parts[0]
                        fetch_items = parts[1] if len(parts) > 1 else "(RFC822.HEADER RFC822.TEXT)"
                        
                        messages = self.mailbox.get_messages(authenticated_user)
                        
                        # Parse range (e.g., "1:*", "1", "1:5")
                        if msg_range == "1:*":
                            msg_ids = [m['id'] for m in messages]
                        elif ':' in msg_range:
                            start, end = msg_range.split(':')
                            start = int(start)
                            end = int(end)
                            msg_ids = [m['id'] for m in messages if start <= m['id'] <= end]
                        else:
                            msg_ids = [int(msg_range)]
                        
                        # Send FETCH responses
                        for msg_id in msg_ids:
                            message = self.mailbox.get_message(authenticated_user, msg_id)
                            if message:
                                response_lines = [
                                    f"Subject: {message.get('subject', 'No Subject')}",
                                    f"From: {message.get('from', '')}",
                                    f"To: {message.get('to', '')}",
                                    f"Date: {message.get('timestamp', '')}",
                                    "",
                                    message.get('body', '')
                                ]
                                body = '\r\n'.join(response_lines)
                                size = len(body)
                                
                                self.send_untagged_response(
                                    f'{msg_id} FETCH (RFC822 {{{size}}} "{body}")'
                                )
                        
                        self.send_response(tag, "OK", "FETCH completed")
                    else:
                        self.send_response(tag, "BAD", "Syntax: FETCH message_set (items)")
            
            # LOGOUT command
            elif command == "LOGOUT":
                self.send_untagged_response("BYE [LOGOUT] Server closing connection")
                self.send_response(tag, "OK", "LOGOUT completed")
                break
            
            # Unknown command
            else:
                self.send_response(tag, "BAD", "Unknown command")
        
        self.client_socket.close()
        print(f"Client {self.client_address[0]}:{self.client_address[1]} disconnected")


# Entry point to start the IMAP server.
if __name__ == "__main__":
    server = IMAPServer(host='localhost', port=1143)
    server.start()
