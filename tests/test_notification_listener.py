from app.notifications.notification_listener import NotificationParser


def test_parse_notification_extracts_application_title_and_body():
    raw = '''
method call
   string "WhatsApp"
   uint32 0
   string "whatsapp"
   string "New message"
   string "Hello, how are you?"
   array [
   ]
   array [
      dict entry(
         string "urgency"
         variant byte 1
      )
   ]
   int32 -1
'''

    notification = NotificationParser.parse(raw)

    assert notification["application"] == "WhatsApp"
    assert notification["title"] == "New message"
    assert notification["body"] == "Hello, how are you?"
    assert notification["urgency"] == 1


def test_parse_notification_handles_empty_body():
    raw = '''
method call
   string "Firefox"
   uint32 0
   string ""
   string "Download complete"
   string ""
   array [
   ]
   array [
   ]
   int32 -1
'''

    notification = NotificationParser.parse(raw)

    assert notification["application"] == "Firefox"
    assert notification["title"] == "Download complete"
    assert notification["body"] == ""
    assert notification["urgency"] == 1


def test_ignore_kara_notifications():
    assert NotificationParser.should_ignore("Kara") is True
    assert NotificationParser.should_ignore("kara") is True
    assert NotificationParser.should_ignore("WhatsApp") is False


def test_listener_delivers_valid_notification():
    from app.notifications.notification_listener import NotificationListener

    received = []

    listener = NotificationListener(
        on_notification=received.append
    )

    raw = '''
method call
   string "WhatsApp"
   uint32 0
   string "whatsapp"
   string "New message"
   string "Hello!"
   array [
   ]
   array [
      dict entry(
         string "urgency"
         variant byte 1
      )
   ]
   int32 -1
'''

    listener._handle_message(raw)

    assert len(received) == 1
    assert received[0]["application"] == "WhatsApp"
    assert received[0]["title"] == "New message"


def test_listener_ignores_kara_notifications():
    from app.notifications.notification_listener import NotificationListener

    received = []

    listener = NotificationListener(
        on_notification=received.append
    )

    raw = '''
method call
   string "Kara"
   uint32 0
   string ""
   string "System alert"
   string "CPU usage is high"
   array [
   ]
   array [
   ]
   int32 -1
'''

    listener._handle_message(raw)

    assert received == []


def test_listener_ignores_malformed_notifications():
    from app.notifications.notification_listener import NotificationListener

    received = []

    listener = NotificationListener(
        on_notification=received.append
    )

    listener._handle_message('method call\\nstring "Incomplete"')

    assert received == []

def test_parse_notification_extracts_replaces_id():
    raw = '''
method call
   string "WhatsApp"
   uint32 42
   string "whatsapp"
   string "New message"
   string "Hello again!"
   array [
   ]
   array [
      dict entry(
         string "urgency"
         variant byte 1
      )
   ]
   int32 -1
'''

    notification = NotificationParser.parse(raw)

    assert notification["replaces_id"] == 42


def test_parse_new_notification_has_zero_replaces_id():
    raw = '''
method call
   string "Firefox"
   uint32 0
   string ""
   string "Download complete"
   string ""
   array [
   ]
   array [
   ]
   int32 -1
'''

    notification = NotificationParser.parse(raw)

    assert notification["replaces_id"] == 0