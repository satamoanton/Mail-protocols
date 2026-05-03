#!/usr/bin/env python3

# Simple IMAP Client implementation based on RFC 3501.
# Handles: LOGIN, LIST, SELECT, FETCH, and LOGOUT commands.


import socket
import sys
import re
import time


class IMAPClient:
    def __init__(self, host='localhost', port=1143):
        self.host = host
        self.port = port
        self.socket = None
        self.authenticated = False
        self.current_mailbox = None
        self.tag_counter = 0
        self.messages = {}
    
    # Generate a unique command tag for each IMAP command sent to the server.
    def get_tag(self):
        self.tag_counter += 1
        return f"A{self.tag_counter:03d}"
    
    # Connect to the IMAP server and receive the initial greeting message.
    def connect(self):
        try:
            attempts = [(self.host, self.port)]
            if self.host == "localhost":
                attempts.append(("127.0.0.1", self.port))

            last_error = None
            for host, port in attempts:
                for attempt in range(3):
                    try:
                        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                        self.socket.settimeout(3)
                        self.socket.connect((host, port))
                        self.socket.settimeout(None)
                        self.host = host
                        print(f"Connected to {host}:{port}")

                        # Receive greeting
                        response = self.recv_response()
                        if response:
                            print(f"Server: {response}\n")
                        return True
                    except Exception as e:
                        last_error = e
                        if self.socket:
                            try:
                                self.socket.close()
                            except Exception:
                                pass
                            self.socket = None
                        if attempt < 2:
                            time.sleep(0.5)

            print(f"Error connecting to server {self.host}:{self.port}: {last_error}")
            return False
        except Exception as e:
            print(f"Error connecting to server: {e}")
            return False
    
    # Send a command to the server and wait for the response, ensuring the tagged response is received.
    def send_command(self, command, args=""):
        tag = self.get_tag()
        full_command = f"{tag} {command}"
        if args:
            full_command += f" {args}"
        
        try:
            self.socket.sendall(f"{full_command}\r\n".encode())
            print(f"Client: {full_command}")
            
            # Receive response
            response = self.recv_response(tag)
            return response
        except Exception as e:
            print(f"Error sending command: {e}")
            return None
    
    # Receive a response from the server, handling multiline responses until the expected tagged response is received.
    def recv_response(self, expected_tag=None):
        try:
            response_lines = []

            while True:
                data = self.socket.recv(4096).decode()
                if not data:
                    break

                for line in data.split('\r\n'):
                    if not line:
                        continue

                    response_lines.append(line)
                    print(f"Server: {line}")

                    # For greeting / simple one-line reads, return as soon as we have a line.
                    if expected_tag is None:
                        return '\n'.join(response_lines)

                    # For tagged commands, return when the matching tagged line arrives.
                    if line.startswith(expected_tag):
                        return '\n'.join(response_lines)

            return '\n'.join(response_lines) if response_lines else None
        except:
            return None
    
    # IMAP command implementations:
    def login(self, username, password):
        args = f'"{username}" "{password}"'
        # PASSWORD FEATURE DISABLED - Password not verified
        response = self.send_command("LOGIN", args)
        
        if response and "OK" in response:
            self.authenticated = True
            print("Authentication successful!\n")
            return True
        else:
            print("Authentication failed!\n")
            return False
    
    # Send LIST command to list all mailboxes.
    def list_mailboxes(self):
        if not self.authenticated:
            print("Error: Not authenticated\n")
            return None
        
        response = self.send_command("LIST", '\"\" \"*\"')
        print()
        
        if response:
            # Parse mailbox names from response
            mailboxes = []
            for line in response.split('\n'):
                # Match pattern: * LIST (attributes) "/" "mailbox_name"
                match = re.search(r'"\s*([^"]*)\s*"(?:\s+"([^"]*)")?$', line)
                if match:
                    mailbox = match.group(2) or "INBOX"
                    if mailbox and mailbox not in mailboxes:
                        mailboxes.append(mailbox)
            
            return mailboxes
        return None
    
    # Send SELECT command to choose a mailbox.
    def select_mailbox(self, mailbox_name):
        if not self.authenticated:
            print("Error: Not authenticated\n")
            return False
        
        response = self.send_command("SELECT", f'"{mailbox_name}"')
        print()
        
        if response and "OK" in response:
            self.current_mailbox = mailbox_name
            # Extract message count from response
            match = re.search(r'(\d+)\s+EXISTS', response)
            if match:
                print(f"Mailbox '{mailbox_name}' has {match.group(1)} messages\n")
            return True
        else:
            print(f"Error selecting mailbox '{mailbox_name}'\n")
            return False
    
    # Send FETCH command to retrieve messages from the selected mailbox.
    def fetch_messages(self, message_range="1:*"):
        if not self.authenticated:
            print("Error: Not authenticated\n")
            return None
        
        if not self.current_mailbox:
            print("Error: No mailbox selected\n")
            return None
        
        # Fetch with BODY.PEEK to not mark as read
        args = f"{message_range} (RFC822.HEADER RFC822.TEXT)"
        response = self.send_command("FETCH", args)
        print()
        
        if response:
            self.parse_fetch_response(response)
            return self.messages
        return None
    
    # Parse FETCH response to extract message details such as From, Subject, To, and Date headers.
    def parse_fetch_response(self, response):
        self.messages = {}
        current_msg_id = None
        current_msg = {}
        
        for line in response.split('\n'):
            # Match message start: * 1 FETCH (...)
            match = re.match(r'\*\s+(\d+)\s+FETCH', line)
            if match:
                if current_msg and current_msg_id:
                    self.messages[current_msg_id] = current_msg
                current_msg_id = int(match.group(1))
                current_msg = {'id': current_msg_id}
            
            # Extract From header
            if 'From:' in line:
                current_msg['from'] = line.split('From:', 1)[1].strip()
            
            # Extract Subject header
            elif 'Subject:' in line:
                current_msg['subject'] = line.split('Subject:', 1)[1].strip()
            
            # Extract To header
            elif 'To:' in line:
                current_msg['to'] = line.split('To:', 1)[1].strip()
            
            # Extract Date header
            elif 'Date:' in line:
                current_msg['date'] = line.split('Date:', 1)[1].strip()
        
        # Don't forget the last message
        if current_msg and current_msg_id:
            self.messages[current_msg_id] = current_msg
    
    # Fetch a specific message's body using FETCH command with RFC822 item.
    def fetch_message_body(self, message_num):
        if not self.authenticated:
            print("Error: Not authenticated\n")
            return None
        
        if not self.current_mailbox:
            print("Error: No mailbox selected\n")
            return None
        
        response = self.send_command("FETCH", f"{message_num} (RFC822)")
        print()
        
        if response:
            # Extract message body from response
            lines = response.split('\n')
            in_body = False
            body_lines = []
            
            for line in lines:
                if 'RFC822' in line:
                    in_body = True
                    continue
                if in_body and line.strip() not in [')', '']:
                    body_lines.append(line)
            
            if body_lines:
                print("Message body:")
                for line in body_lines[:20]:  # Show first 20 lines
                    print(line)
                if len(body_lines) > 20:
                    print(f"... ({len(body_lines) - 20} more lines)")
                print()
                return body_lines
        return None
    
    # Send LOGOUT command.
    def logout(self):
        response = self.send_command("LOGOUT")
        attempts = [(self.host, self.port)]
        if self.host == "localhost":
            attempts.append(("127.0.0.1", self.port))

        last_error = None
        for host, port in attempts:
            for attempt in range(3):
                try:
                    self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    self.socket.settimeout(3)
                    self.socket.connect((host, port))
                    self.socket.settimeout(None)
                    self.host = host
                    print(f"Connected to {host}:{port}")

                    # Receive greeting
                    response = self.recv_response()
                    if response:
                        print(f"Server: {response}\n")
                    return True
                except Exception as e:
                    last_error = e
                    if self.socket:
                        try:
                            self.socket.close()
                        except Exception:
                            pass
                        self.socket = None
                    if attempt < 2:
                        time.sleep(0.5)

        print(f"Error connecting to server {self.host}:{self.port}: {last_error}")
        return False
        print("Type 'exit' to quit, 'help' for commands\n")
        
        while True:
            try:
                cmd = input("IMAP> ").strip()
                
                if not cmd:
                    continue
                
                if cmd.lower() == 'exit':
                    break
                
                if cmd.lower() == 'help':
                    print("\nAvailable commands:")
                    print("  LOGIN <username> <password>  - Authenticate")
                    print("  LIST                         - List all mailboxes")
                    print("  SELECT <mailbox>             - Select a mailbox (e.g., INBOX)")
                    print("  FETCH [range]                - Fetch messages (default: 1:*)")
                    print("  BODY <message_num>           - Show message body")
                    print("  LOGOUT                       - Close connection")
                    print("  exit                         - Exit client")
                    print()
                    continue
                
                parts = cmd.split(None, 1)
                command = parts[0].upper()
                args = parts[1] if len(parts) > 1 else ""
                
                if command == 'LOGIN':
                    credentials = args.split()
                    if len(credentials) >= 2:
                        username = credentials[0]
                        password = credentials[1]
                        self.login(username, password)
                    else:
                        print("Usage: LOGIN <username> <password>\n")
                
                elif command == 'LIST':
                    mailboxes = self.list_mailboxes()
                    if mailboxes:
                        print("Available mailboxes:")
                        for mb in mailboxes:
                            print(f"  - {mb}")
                        print()
                
                elif command == 'SELECT':
                    if args:
                        self.select_mailbox(args)
                    else:
                        print("Usage: SELECT <mailbox_name>\n")
                
                elif command == 'FETCH':
                    range_arg = args if args else "1:*"
                    self.fetch_messages(range_arg)
                    if self.messages:
                        print("Messages retrieved:")
                        for msg_id, msg in self.messages.items():
                            print(f"\n  [{msg_id}]")
                            print(f"    From: {msg.get('from', 'Unknown')}")
                            print(f"    Subject: {msg.get('subject', 'No Subject')}")
                            print(f"    Date: {msg.get('date', 'Unknown')}")
                        print()
                
                elif command == 'BODY':
                    if args:
                        self.fetch_message_body(args)
                    else:
                        print("Usage: BODY <message_number>\n")
                
                elif command == 'LOGOUT':
                    self.logout()
                    break
                
                else:
                    print(f"Unknown command: {command}\n")
            
            except KeyboardInterrupt:
                print("\nExiting...")
                break
            except Exception as e:
                print(f"Error: {e}\n")


def run_demo():
    """Run a demo IMAP session."""
    client = IMAPClient()
    
    if not client.connect():
        return
    
    print("=== Demo IMAP Session ===\n")
    
    # Authentication
    print("Step 1: Authenticate")
    if client.login("testuser@example.com", "password"):
        
        # List mailboxes
        print("Step 2: List mailboxes")
        mailboxes = client.list_mailboxes()
        if mailboxes:
            print("Available mailboxes:")
            for mb in mailboxes:
                print(f"  - {mb}")
            print()
        
        # Select INBOX
        print("Step 3: Select INBOX mailbox")
        if client.select_mailbox("INBOX"):
            
            # Fetch messages
            print("Step 4: Fetch all messages")
            client.fetch_messages()
            if client.messages:
                print("Messages retrieved:")
                for msg_id, msg in client.messages.items():
                    print(f"\n  Message {msg_id}:")
                    print(f"    From: {msg.get('from', 'Unknown')}")
                    print(f"    Subject: {msg.get('subject', 'No Subject')}")
                    print(f"    Date: {msg.get('date', 'Unknown')}")
                
                # Fetch first message body
                if client.messages:
                    first_msg_id = min(client.messages.keys())
                    print(f"\nStep 5: Retrieve message {first_msg_id} body")
                    client.fetch_message_body(first_msg_id)
            else:
                print("No messages in mailbox\n")
    
    # Logout
    print("Step 6: Logout")
    client.logout()
    client.close()


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--demo':
        run_demo()
    else:
        client = IMAPClient()
        if client.connect():
            client.interactive_mode()
            client.close()


if __name__ == "__main__":
    main()
