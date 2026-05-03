#!/usr/bin/env python3

# Simple SMTP Client for testing the SMTP server.
# Based on RFC 821.


import socket
import sys


class SMTPClient:
    def __init__(self, host='localhost', port=2525):
        self.host = host
        self.port = port
        self.socket = None
    
    # Connect to the SMTP server.
    def connect(self):
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            print(f"Connected to {self.host}:{self.port}")
            
            # Receive greeting
            response = self.recv_response()
            if response:
                print(f"Server: {response}")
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
            data = self.socket.recv(1024).decode().strip()
            return data if data else None
        except:
            return None
    
    # Send message data to the server (during DATA phase).
    def send_data(self, lines):
        try:
            for line in lines:
                self.socket.sendall(f"{line}\r\n".encode())
                print(f"  {line}")
            
            # Send end-of-data marker
            self.socket.sendall(b".\r\n")
            print("  .")
            
            response = self.recv_response()
            if response:
                print(f"Server: {response}\n")
            return response
        except Exception as e:
            print(f"Error sending data: {e}")
            return None
    
    # Close the connection to the server.
    def close(self):
        if self.socket:
            self.socket.close()
            print("Connection closed.")
    
    # Interactive mode for manual SMTP commands.
    def interactive_mode(self):
        print("\n=== SMTP Client Interactive Mode ===")
        print("Type SMTP commands (HELO, MAIL FROM, RCPT TO, DATA, QUIT, etc.)")
        print("Type 'exit' to quit, 'help' for commands\n")
        
        while True:
            try:
                cmd = input("SMTP> ").strip()
                
                if not cmd:
                    continue
                
                if cmd.lower() == 'exit':
                    break
                
                if cmd.lower() == 'help':
                    print("\nAvailable commands:")
                    print("  HELO <hostname>           - Identify the client")
                    print("  MAIL FROM:<address>       - Specify sender")
                    print("  RCPT TO:<address>         - Specify recipient")
                    print("  DATA                      - Start sending message")
                    print("  QUIT                      - Close connection")
                    print("  exit                      - Exit client")
                    print()
                    continue
                
                if cmd.upper() == 'DATA':
                    response = self.send_command(cmd)
                    if response and response.startswith('354'):
                        # In data mode
                        print("Enter message lines (end with '.' on a new line):")
                        lines = []
                        while True:
                            line = input()
                            if line == '.':
                                break
                            lines.append(line)
                        self.send_data(lines)
                    continue
                
                self.send_command(cmd)
                
                if cmd.upper() == 'QUIT':
                    break
            
            except KeyboardInterrupt:
                print("\nExiting...")
                break
            except Exception as e:
                print(f"Error: {e}")


def run_demo():
    """Run a demo SMTP session."""
    client = SMTPClient()
    
    if not client.connect():
        return
    
    # Demo sequence
    print("\n=== Demo SMTP Session ===\n")
    
    client.send_command("HELO testclient.example.com")
    client.send_command("MAIL FROM:<sender@example.com>")
    client.send_command("RCPT TO:<recipient@example.com>")
    client.send_command("RCPT TO:<another@example.com>")
    
    # Send data
    response = client.send_command("DATA")
    if response and response.startswith('354'):
        message_lines = [
            "Subject: Test Email",
            "From: sender@example.com",
            "To: recipient@example.com",
            "",
            "This is a test email.",
            "It demonstrates the SMTP protocol."
        ]
        client.send_data(message_lines)
    
    client.send_command("QUIT")
    client.close()


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--demo':
        run_demo()
    else:
        client = SMTPClient()
        if client.connect():
            client.interactive_mode()
            client.close()


if __name__ == "__main__":
    main()
