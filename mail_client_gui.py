#!/usr/bin/env python3

# Graphical Mail Client for SMTP, POP3, and IMAP
# Provides a user-friendly interface to send and receive emails.


import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import socket
import threading
from smtp_client import SMTPClient
from pop3_client import POP3Client
from imap_client import IMAPClient


class MailClientGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Mail Client - SMTP/POP3/IMAP")
        self.root.geometry("900x700")
        
        # Initialize protocol clients
        self.smtp_client = None
        self.pop3_client = None
        self.imap_client = None
        self.imap_message_ids = []
        self.pop3_message_ids = []
        
        # Create notebook (tabs)
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Create tabs
        self.compose_frame = ttk.Frame(self.notebook)
        self.inbox_frame = ttk.Frame(self.notebook)
        self.settings_frame = ttk.Frame(self.notebook)
        
        self.notebook.add(self.compose_frame, text="Compose")
        self.notebook.add(self.inbox_frame, text="Inbox")
        self.notebook.add(self.settings_frame, text="Settings")
        
        # Initialize tabs
        self.setup_compose_tab()
        self.setup_inbox_tab()
        self.setup_settings_tab()
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = tk.Label(root, textvariable=self.status_var, bd=1, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Default settings
        self.smtp_host = "localhost"
        self.smtp_port = 2525
        self.pop3_host = "localhost"
        self.pop3_port = 1110
        self.imap_host = "localhost"
        self.imap_port = 1143
        self.protocol = "IMAP"
    
    # Setup the Compose email tab with fields for From, To, Subject, and Body.
    def setup_compose_tab(self):
        frame = ttk.LabelFrame(self.compose_frame, text="Send Email", padding=10)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # From
        ttk.Label(frame, text="From:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.from_entry = ttk.Entry(frame, width=50)
        self.from_entry.insert(0, "sender@example.com")
        self.from_entry.grid(row=0, column=1, sticky=tk.EW, pady=5)
        
        # To
        ttk.Label(frame, text="To:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.to_entry = ttk.Entry(frame, width=50)
        self.to_entry.insert(0, "recipient@example.com")
        self.to_entry.grid(row=1, column=1, sticky=tk.EW, pady=5)
        
        # Subject
        ttk.Label(frame, text="Subject:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.subject_entry = ttk.Entry(frame, width=50)
        self.subject_entry.insert(0, "Test Email")
        self.subject_entry.grid(row=2, column=1, sticky=tk.EW, pady=5)
        
        # Body
        ttk.Label(frame, text="Message:").grid(row=3, column=0, sticky=tk.NW, pady=5)
        self.body_text = scrolledtext.ScrolledText(frame, height=12, width=60)
        self.body_text.insert(tk.END, "Hello,\n\nThis is a test email.\n")
        self.body_text.grid(row=3, column=1, sticky=tk.NSEW, pady=5)
        
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(3, weight=1)
        
        # Send button
        button_frame = ttk.Frame(self.compose_frame)
        button_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(button_frame, text="Send Email", command=self.send_email).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Clear", command=self.clear_compose).pack(side=tk.LEFT, padx=5)
    
    # Setup the Inbox tab with connection settings and message list.
    def setup_inbox_tab(self):
        # Connection frame
        conn_frame = ttk.LabelFrame(self.inbox_frame, text="Connection", padding=5)
        conn_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # Protocol selection
        ttk.Label(conn_frame, text="Protocol:").pack(side=tk.LEFT, padx=5)
        self.protocol_var = tk.StringVar(value="IMAP")
        protocol_combo = ttk.Combobox(conn_frame, textvariable=self.protocol_var, 
                                     values=["IMAP", "POP3"], state="readonly", width=10)
        protocol_combo.pack(side=tk.LEFT, padx=5)
        
        # Username
        ttk.Label(conn_frame, text="Username:").pack(side=tk.LEFT, padx=5)
        self.username_entry = ttk.Entry(conn_frame, width=20)
        self.username_entry.insert(0, "testuser@example.com")
        self.username_entry.pack(side=tk.LEFT, padx=5)
        
        # Password
        # PASSWORD FEATURE DISABLED
        # ttk.Label(conn_frame, text="Password:").pack(side=tk.LEFT, padx=5)
        # self.password_entry = ttk.Entry(conn_frame, show="*", width=15)
        # self.password_entry.insert(0, "password")
        # self.password_entry.pack(side=tk.LEFT, padx=5)
        
        # Connect button
        ttk.Button(conn_frame, text="Connect & Load", command=self.load_inbox).pack(side=tk.LEFT, padx=5)
        
        # Main content frame
        content_frame = ttk.Frame(self.inbox_frame)
        content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Messages list
        list_frame = ttk.LabelFrame(content_frame, text="Messages", padding=5)
        list_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=5, pady=5)
        
        # Scrollbar for list
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.messages_listbox = tk.Listbox(list_frame, height=20, width=40, yscrollcommand=scrollbar.set)
        self.messages_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.messages_listbox.bind('<<ListboxSelect>>', self.on_message_select)
        scrollbar.config(command=self.messages_listbox.yview)
        
        # Message content
        content_detail_frame = ttk.LabelFrame(content_frame, text="Message Content", padding=5)
        content_detail_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.message_text = scrolledtext.ScrolledText(content_detail_frame, height=20, width=50, state=tk.DISABLED)
        self.message_text.pack(fill=tk.BOTH, expand=True)
    
    # Setup the Settings tab with fields to configure server connection details.
    def setup_settings_tab(self):
        frame = ttk.LabelFrame(self.settings_frame, text="Server Settings", padding=10)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # SMTP Settings
        ttk.Label(frame, text="SMTP Server", font=("Arial", 10, "bold")).grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=10)
        
        ttk.Label(frame, text="Host:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.smtp_host_entry = ttk.Entry(frame, width=30)
        self.smtp_host_entry.insert(0, "localhost")
        self.smtp_host_entry.grid(row=1, column=1, sticky=tk.EW, pady=5)
        
        ttk.Label(frame, text="Port:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.smtp_port_entry = ttk.Entry(frame, width=30)
        self.smtp_port_entry.insert(0, "2525")
        self.smtp_port_entry.grid(row=2, column=1, sticky=tk.EW, pady=5)
        
        # POP3 Settings
        ttk.Label(frame, text="POP3 Server", font=("Arial", 10, "bold")).grid(row=3, column=0, columnspan=2, sticky=tk.W, pady=10)
        
        ttk.Label(frame, text="Host:").grid(row=4, column=0, sticky=tk.W, pady=5)
        self.pop3_host_entry = ttk.Entry(frame, width=30)
        self.pop3_host_entry.insert(0, "localhost")
        self.pop3_host_entry.grid(row=4, column=1, sticky=tk.EW, pady=5)
        
        ttk.Label(frame, text="Port:").grid(row=5, column=0, sticky=tk.W, pady=5)
        self.pop3_port_entry = ttk.Entry(frame, width=30)
        self.pop3_port_entry.insert(0, "1110")
        self.pop3_port_entry.grid(row=5, column=1, sticky=tk.EW, pady=5)
        
        # IMAP Settings
        ttk.Label(frame, text="IMAP Server", font=("Arial", 10, "bold")).grid(row=6, column=0, columnspan=2, sticky=tk.W, pady=10)
        
        ttk.Label(frame, text="Host:").grid(row=7, column=0, sticky=tk.W, pady=5)
        self.imap_host_entry = ttk.Entry(frame, width=30)
        self.imap_host_entry.insert(0, "localhost")
        self.imap_host_entry.grid(row=7, column=1, sticky=tk.EW, pady=5)
        
        ttk.Label(frame, text="Port:").grid(row=8, column=0, sticky=tk.W, pady=5)
        self.imap_port_entry = ttk.Entry(frame, width=30)
        self.imap_port_entry.insert(0, "1143")
        self.imap_port_entry.grid(row=8, column=1, sticky=tk.EW, pady=5)
        
        # Save button
        ttk.Button(frame, text="Save Settings", command=self.save_settings).grid(row=9, column=0, columnspan=2, pady=20)
        
        frame.columnconfigure(1, weight=1)
    
    # Send an email via SMTP using the details from the Compose tab.
    def send_email(self):
        def send_in_thread():
            try:
                self.update_status("Connecting to SMTP server...")
                self.smtp_client = SMTPClient(self.smtp_host, self.smtp_port)
                
                if not self.smtp_client.connect():
                    messagebox.showerror("Error", "Failed to connect to SMTP server")
                    return
                
                self.update_status("Sending email...")
                
                from_addr = self.from_entry.get()
                to_addr = self.to_entry.get()
                subject = self.subject_entry.get()
                body = self.body_text.get("1.0", tk.END)
                
                # Send HELO
                self.smtp_client.send_command(f"HELO mail.client")
                
                # Send MAIL FROM
                self.smtp_client.send_command(f"MAIL FROM:<{from_addr}>")
                
                # Send RCPT TO
                for recipient in to_addr.split(';'):
                    self.smtp_client.send_command(f"RCPT TO:<{recipient.strip()}>")
                
                # Send DATA
                response = self.smtp_client.send_command("DATA")
                if response and response.startswith("354"):
                    lines = [f"Subject: {subject}", f"From: {from_addr}", f"To: {to_addr}", ""] + body.split('\n')
                    self.smtp_client.send_data(lines)
                
                # Send QUIT
                self.smtp_client.send_command("QUIT")
                self.smtp_client.close()
                
                self.update_status("Email sent successfully!")
                messagebox.showinfo("Success", "Email sent successfully!")
            except Exception as e:
                self.update_status(f"Error: {str(e)}")
                messagebox.showerror("Error", f"Failed to send email: {str(e)}")
        
        thread = threading.Thread(target=send_in_thread, daemon=True)
        thread.start()
    
    # Load inbox messages from the selected protocol (IMAP or POP3) and display them in the listbox.
    def load_inbox(self):
        def load_in_thread():
            try:
                self.messages_listbox.delete(0, tk.END)
                self.message_text.config(state=tk.NORMAL)
                self.message_text.delete("1.0", tk.END)
                self.message_text.config(state=tk.DISABLED)
                self.imap_message_ids = []
                self.pop3_message_ids = []
                
                protocol = self.protocol_var.get()
                username = self.username_entry.get()
                imap_host = self.imap_host_entry.get().strip() or "localhost"
                imap_port = int(self.imap_port_entry.get())
                # PASSWORD FEATURE DISABLED - Use default password
                password = "password"
                
                if protocol == "IMAP":
                    self.update_status("Connecting to IMAP server...")
                    self.imap_client = IMAPClient(imap_host, imap_port)
                    
                    if not self.imap_client.connect():
                        messagebox.showerror(
                            "Error",
                            f"Failed to connect to IMAP server at {imap_host}:{imap_port}.\n\nStart imap_server.py first, or use the startup script."
                        )
                        return
                    
                    # PASSWORD FEATURE DISABLED - Password not required
                    # if not self.imap_client.login(username, password):
                    #     messagebox.showerror("Error", "Authentication failed")
                    #     return
                    if not self.imap_client.login(username, "password"):
                        messagebox.showerror("Error", "Authentication failed")
                        return
                    
                    self.update_status("Loading mailboxes...")
                    if self.imap_client.select_mailbox("INBOX"):
                        self.update_status("Fetching messages...")
                        self.imap_client.fetch_messages()
                        
                        if self.imap_client.messages:
                            for msg_id, msg in sorted(self.imap_client.messages.items()):
                                subject = msg.get('subject', 'No Subject')[:50]
                                from_addr = msg.get('from', 'Unknown')[:30]
                                display_text = f"[{msg_id}] {subject} - {from_addr}"
                                self.messages_listbox.insert(tk.END, display_text)
                                self.imap_message_ids.append(msg_id)
                        
                        self.update_status("Ready")
                    else:
                        messagebox.showerror("Error", "Failed to select INBOX")
                
                elif protocol == "POP3":
                    self.update_status("Connecting to POP3 server...")
                    self.pop3_client = POP3Client(self.pop3_host, self.pop3_port)
                    
                    if not self.pop3_client.connect():
                        messagebox.showerror("Error", "Failed to connect to POP3 server")
                        return
                    
                    if not self.pop3_client.user(username):
                        messagebox.showerror("Error", "User not found")
                        return
                    
                    # PASSWORD FEATURE DISABLED - Password not required
                    # if not self.pop3_client.passwd(password):
                    #     messagebox.showerror("Error", "Authentication failed")
                    #     return
                    if not self.pop3_client.passwd("password"):
                        messagebox.showerror("Error", "Authentication failed")
                        return
                    
                    self.update_status("Fetching messages...")
                    messages = self.pop3_client.list_messages()
                    
                    if messages:
                        for i, msg_line in enumerate(messages, 1):
                            parts = msg_line.split()
                            msg_id = int(parts[0]) if parts and parts[0].isdigit() else i
                            display_text = f"[{i}] Message (size: {msg_line.split()[-1] if msg_line.split() else '?'} bytes)"
                            self.messages_listbox.insert(tk.END, display_text)
                            self.pop3_message_ids.append(msg_id)
                    
                    self.update_status("Ready")
            
            except Exception as e:
                self.update_status(f"Error: {str(e)}")
                messagebox.showerror("Error", f"Failed to load inbox: {str(e)}")
        
        thread = threading.Thread(target=load_in_thread, daemon=True)
        thread.start()
    
    # Handle message selection from list and display the full content in the message text area.
    def on_message_select(self, event):
        selection = self.messages_listbox.curselection()
        if not selection:
            return
        
        index = selection[0]
        
        def fetch_in_thread():
            try:
                if self.protocol_var.get() == "IMAP" and self.imap_client:
                    # Get message ID from messages dict
                    if index >= len(self.imap_message_ids):
                        return
                    msg_id = self.imap_message_ids[index]
                    msg = self.imap_client.messages[msg_id]
                    
                    content = f"From: {msg.get('from', 'Unknown')}\n"
                    content += f"Subject: {msg.get('subject', 'No Subject')}\n"
                    content += f"Date: {msg.get('date', 'Unknown')}\n"
                    content += f"To: {msg.get('to', 'Unknown')}\n"
                    content += "\n" + msg.get('body', '')
                    
                elif self.protocol_var.get() == "POP3" and self.pop3_client:
                    # Fetch message from POP3
                    if index >= len(self.pop3_message_ids):
                        return
                    msg_num = self.pop3_message_ids[index]
                    message_lines = self.pop3_client.retr(msg_num)
                    if message_lines:
                        content = "\n".join(message_lines)
                    else:
                        content = "Failed to retrieve message"
                
                self.message_text.config(state=tk.NORMAL)
                self.message_text.delete("1.0", tk.END)
                self.message_text.insert("1.0", content)
                self.message_text.config(state=tk.DISABLED)
            
            except Exception as e:
                self.update_status(f"Error fetching message: {str(e)}")
        
        thread = threading.Thread(target=fetch_in_thread, daemon=True)
        thread.start()
    
    # Clear the compose fields.
    def clear_compose(self):
        self.from_entry.delete(0, tk.END)
        self.from_entry.insert(0, "sender@example.com")
        self.to_entry.delete(0, tk.END)
        self.to_entry.insert(0, "recipient@example.com")
        self.subject_entry.delete(0, tk.END)
        self.subject_entry.insert(0, "Test Email")
        self.body_text.delete("1.0", tk.END)
        self.body_text.insert(tk.END, "Hello,\n\nThis is a test email.\n")
    
    # Save server settings.
    def save_settings(self):
        try:
            self.smtp_host = self.smtp_host_entry.get()
            self.smtp_port = int(self.smtp_port_entry.get())
            self.pop3_host = self.pop3_host_entry.get()
            self.pop3_port = int(self.pop3_port_entry.get())
            self.imap_host = self.imap_host_entry.get()
            self.imap_port = int(self.imap_port_entry.get())
            
            messagebox.showinfo("Success", "Settings saved successfully!")
            self.update_status("Settings saved")
        except ValueError:
            messagebox.showerror("Error", "Invalid port number")
    
    # Update status bar.
    def update_status(self, message):
        self.status_var.set(message)
        self.root.update()


def main():
    root = tk.Tk()
    app = MailClientGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
