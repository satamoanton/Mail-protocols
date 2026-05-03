#!/usr/bin/env python3

# Simple SMTP Server implementation based on RFC 821.
# Handles: HELO, MAIL FROM, RCPT TO, DATA, and QUIT commands.
# Stores all received messages in a shared mailbox.

import socket
import sys
from datetime import datetime
from mailbox import get_mailbox


class SMTPServer:
    def __init__(self, host='localhost', port=2525):
        self.host = host
        self.port = port
        self.server_socket = None
        self.client_socket = None
        self.client_address = None
        
    # Start the SMTP server and listen for incoming connections.
    def start(self):
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(1)
        print(f"SMTP Server listening on {self.host}:{self.port}")
        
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
    
    # Send an SMTP response to the client with the given code and message.
    def send_response(self, code, message):
        response = f"{code} {message}\r\n"
        self.client_socket.sendall(response.encode())
        print(f">>> {code} {message}")
    
    # Receive and parse a command from the client.
    def recv_command(self):
        try:
            data = self.client_socket.recv(1024).decode().strip()
            if data:
                print(f"<<< {data}")
                return data.upper().split(None, 1)
            return None
        except:
            return None
    
    # Handle a client connection and process SMTP commands.
    def handle_client(self):
        # Send greeting
        self.send_response(220, f"{self.host} SMTP Service Ready")
        
        mail_from = None
        rcpt_to = []
        data_mode = False
        message_data = []
        
        while True:
            command = self.recv_command()
            
            if not command:
                break
            
            cmd = command[0]
            args = command[1] if len(command) > 1 else ""
            
            # HELO command
            if cmd == "HELO":
                if args:
                    self.send_response(250, f"Hello {args}, pleased to meet you")
                else:
                    self.send_response(501, "Syntax: HELO hostname")
            
            # MAIL FROM command
            elif cmd == "MAIL":
                if args.startswith("FROM:"):
                    address = args[5:].strip()
                    if address:
                        mail_from = address
                        self.send_response(250, "OK")
                    else:
                        self.send_response(553, "Invalid sender address")
                else:
                    self.send_response(501, "Syntax: MAIL FROM:<address>")
            
            # RCPT TO command
            elif cmd == "RCPT":
                if args.startswith("TO:"):
                    address = args[3:].strip()
                    if address:
                        rcpt_to.append(address)
                        self.send_response(250, "OK")
                    else:
                        self.send_response(553, "Invalid recipient address")
                else:
                    self.send_response(501, "Syntax: RCPT TO:<address>")
            
            # DATA command
            elif cmd == "DATA":
                if not mail_from:
                    self.send_response(503, "Bad sequence of commands")
                elif not rcpt_to:
                    self.send_response(503, "Bad sequence of commands")
                else:
                    self.send_response(354, "Start mail input; end with <CRLF>.<CRLF>")
                    data_mode = True
                    message_data = []
                    
                    while data_mode:
                        try:
                            line = self.client_socket.recv(1024).decode()
                            if not line:
                                break
                            
                            # Split by lines and process
                            for subline in line.split('\r\n'):
                                if subline == '.':
                                    # End of data
                                    self.send_response(250, "Message accepted for delivery")
                                    self.log_message(mail_from, rcpt_to, message_data)
                                    mail_from = None
                                    rcpt_to = []
                                    message_data = []
                                    data_mode = False
                                    break
                                elif subline:
                                    message_data.append(subline)
                                    print(f"    {subline}")
                        except:
                            data_mode = False
                            break
            
            # QUIT command
            elif cmd == "QUIT":
                self.send_response(221, f"{self.host} Service closing transmission channel")
                break
            
            # Unknown command
            else:
                self.send_response(500, "Syntax error, command unrecognized")
        
        self.client_socket.close()
        print(f"Client {self.client_address[0]}:{self.client_address[1]} disconnected")
    
    # Log and store the received message in the mailbox.
    def log_message(self, sender, recipients, message_lines):
        # Extract subject from message
        subject = "No Subject"
        body_start = 0
        
        for i, line in enumerate(message_lines):
            if line.lower().startswith("subject:"):
                subject = line[8:].strip()
            elif line == "":  # Empty line separates headers from body
                body_start = i + 1
                break
        
        body = '\n'.join(message_lines[body_start:]) if body_start > 0 else '\n'.join(message_lines)
        
        # Store message in mailbox for each recipient
        mailbox = get_mailbox()
        for recipient in recipients:
            message_id = mailbox.add_message(
                recipient=recipient,
                sender=sender,
                subject=subject,
                body=body
            )
            print(f"\n[MESSAGE STORED]")
            print(f"Message ID: {message_id}")
            print(f"From: {sender}")
            print(f"To: {recipient}")
            print(f"Subject: {subject}")
            print(f"Timestamp: {datetime.now().isoformat()}")
            print()


if __name__ == "__main__":
    server = SMTPServer(host='localhost', port=2525)
    server.start()
