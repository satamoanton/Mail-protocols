from mailbox import get_mailbox
import json

m = get_mailbox()
msgs = m.get_messages('recipient@example.com')
print('COUNT', len(msgs))
print(json.dumps(msgs, indent=2))
