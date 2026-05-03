#!/usr/bin/env python3

# Shared mailbox storage for SMTP and POP3 servers.
# Stores messages in memory with simple persistence to JSON.


import json
import os
from datetime import datetime
from pathlib import Path


# A simple mailbox implementation that can be used by both SMTP and POP3 servers. Messages are organized by recipient email address.
class Mailbox:

    
    def __init__(self, storage_dir=None):
        # Use a mailbox_data directory located next to this module by default.
        if storage_dir is None:
            self.storage_dir = Path(__file__).parent / 'mailbox_data'
        else:
            self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(exist_ok=True)
        self.users = {}  # {email: {'password': str, 'messages': [...]}}
        self.load_from_disk()
        
        # Initialize with default test users if mailbox is empty
        if not self.users:
            self.add_user('testuser@example.com', 'password')
            self.add_user('user@example.com', 'password')
            self.add_user('admin@example.com', 'admin123')
            print("Initialized mailbox with default test users")
    
    @staticmethod
    # Normalize email addresses by removing angle brackets and converting to lowercase.
    def normalize_email(email):
        if not email:
            return ""
        # Remove angle brackets if present
        email = email.strip('<>')
        # Convert to lowercase for consistency
        email = email.lower()
        return email
    
    # Add a user account to the mailbox.
    def add_user(self, email, password):
        self.load_from_disk()
        email = self.normalize_email(email)
        if email not in self.users:
            self.users[email] = {
                'password': password,
                'messages': []
            }
            self.save_to_disk()
            return True
        return False
    
    # Authenticate a user by verifying their email and password.
    def authenticate_user(self, email, password):
        self.load_from_disk()
        # PASSWORD FEATURE DISABLED
        # if email not in self.users:
        #     return False
        # return self.users[email]['password'] == password
        
        # For now, just check if user exists
        email = self.normalize_email(email)
        if email not in self.users:
            return False
        return True
    
    # Add a message to a user's mailbox.
    def add_message(self, recipient, sender, subject, body):
        """
        Args:
            recipient: Email address of recipient
            sender: Email address of sender
            subject: Email subject line
            body: Email body (list of lines or string)
        """
        self.load_from_disk()
        # Normalize email addresses
        recipient = self.normalize_email(recipient)
        sender = self.normalize_email(sender)
        
        if recipient not in self.users:
            # Auto-create user if they don't exist
            self.add_user(recipient, 'default_password')
        
        if isinstance(body, list):
            body = '\n'.join(body)
        
        message = {
            'id': len(self.users[recipient]['messages']) + 1,
            'from': sender,
            'to': recipient,
            'subject': subject,
            'body': body,
            'timestamp': datetime.now().isoformat(),
            'deleted': False
        }
        
        self.users[recipient]['messages'].append(message)
        self.save_to_disk()
        return message['id']
    
    # Get all non-deleted messages for a user.
    def get_messages(self, email):
        self.load_from_disk()
        email = self.normalize_email(email)
        if email not in self.users:
            return []
        return [m for m in self.users[email]['messages'] if not m.get('deleted', False)]
    
    # Get a specific message by ID for a user.
    def get_message(self, email, message_id):
        self.load_from_disk()
        email = self.normalize_email(email)
        if email not in self.users:
            return None
        
        for msg in self.users[email]['messages']:
            if msg['id'] == message_id and not msg.get('deleted', False):
                return msg
        return None
    
    # Mark a message as deleted.
    def delete_message(self, email, message_id):
        self.load_from_disk()
        email = self.normalize_email(email)
        if email not in self.users:
            return False
        
        for msg in self.users[email]['messages']:
            if msg['id'] == message_id:
                msg['deleted'] = True
                self.save_to_disk()
                return True
        return False
    
    # Undelete a message.
    def undelete_message(self, email, message_id):
        self.load_from_disk()
        email = self.normalize_email(email)
        if email not in self.users:
            return False
        
        for msg in self.users[email]['messages']:
            if msg['id'] == message_id and msg.get('deleted', False):
                msg['deleted'] = False
                self.save_to_disk()
                return True
        return False
    
    # Undelete all messages for a user.
    def reset_deletions(self, email):
        self.load_from_disk()
        email = self.normalize_email(email)
        if email not in self.users:
            return False
        
        for msg in self.users[email]['messages']:
            msg['deleted'] = False
        
        self.save_to_disk()
        return True
    
    # Get mailbox statistics (message count and total size).
    def get_mailbox_stats(self, email):
        self.load_from_disk()
        email = self.normalize_email(email)
        if email not in self.users:
            return None
        
        messages = self.get_messages(email)
        count = len(messages)
        size = sum(len(m['body']) + len(m.get('subject', '')) + len(m.get('from', '')) for m in messages)
        
        return {'count': count, 'size': size}
    
    # Save mailbox data to disk.
    def save_to_disk(self):
        try:
            filepath = self.storage_dir / 'mailbox.json'
            with open(filepath, 'w') as f:
                json.dump(self.users, f, indent=2)
        except Exception as e:
            print(f"Error saving mailbox: {e}")
    
    # Load mailbox data from disk.
    def load_from_disk(self):
        try:
            filepath = self.storage_dir / 'mailbox.json'
            if filepath.exists():
                with open(filepath, 'r') as f:
                    self.users = json.load(f)
        except Exception as e:
            print(f"Error loading mailbox: {e}")
    
    # Permanently delete all messages marked as deleted.
    def clear_deleted_messages(self, email):
        self.load_from_disk()
        email = self.normalize_email(email)
        if email not in self.users:
            return False
        
        self.users[email]['messages'] = [
            m for m in self.users[email]['messages'] 
            if not m.get('deleted', False)
        ]
        self.save_to_disk()
        return True


# Global mailbox instance
_mailbox = None


# Get the global mailbox instance, initializing it if necessary.
def get_mailbox():
    global _mailbox
    if _mailbox is None:
        _mailbox = Mailbox()
    return _mailbox


def initialize_mailbox(storage_dir='./mailbox_data'):
    global _mailbox
    _mailbox = Mailbox(storage_dir)
    return _mailbox
