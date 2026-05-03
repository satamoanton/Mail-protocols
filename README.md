# Mail Protocols Demo

This is a small Python mail app with:

- SMTP server and client
- POP3 server and client
- IMAP server and client
- a simple GUI mail client
- shared mailbox storage in `mailbox_data/mailbox.json`

## Start

Open a terminal in this folder and start the servers:

```bash
python smtp_server.py
python pop3_server.py
python imap_server.py
```

Or use one of the startup scripts:

- Windows: `start_servers.ps1` or `start_servers.bat`
- Linux/macOS: `start_servers.sh`


## Use

In the GUI:

1. Use the Compose tab to send a message.
2. Use the Inbox tab to load mail with POP3 or IMAP.
3. Use the Settings tab if you need to change host or port values.

Default ports:

- SMTP: `2525`
- POP3: `1110`
- IMAP: `1143`

Default test login:

- Username: `testuser@example.com`

## Files

- `smtp_server.py` and `smtp_client.py`
- `pop3_server.py` and `pop3_client.py`
- `imap_server.py` and `imap_client.py`
- `mail_client_gui.py`
- `mailbox.py`
