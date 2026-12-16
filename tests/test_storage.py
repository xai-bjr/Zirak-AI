import tempfile
import unittest

from zirak_ai.storage import ChatStore


class ChatStoreTests(unittest.TestCase):
    def test_chat_round_trip_and_delete(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ChatStore(f"{directory}/chats.sqlite3")
            chat_id = store.new_chat_id()
            messages = [
                {"role": "user", "content": "Hello"},
                {"role": "assistant", "content": "Hi"},
            ]
            store.save_chat(chat_id, "Greeting", messages)
            self.assertEqual(store.load_chat(chat_id)["messages"], messages)
            self.assertEqual(store.list_chats()[0][0:2], (chat_id, "Greeting"))
            store.delete_chat(chat_id)
            self.assertIsNone(store.load_chat(chat_id))


if __name__ == "__main__":
    unittest.main()
