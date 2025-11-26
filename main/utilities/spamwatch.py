import time
from collections import defaultdict, deque


class SpamDetector:
    def __init__(
        self,
        app,
        max_messages=1,
        time_window=10,
        repeated_threshold=3,
        cross_user_threshold=3,
    ):
        self.app = app
        self.max_messages = max_messages
        self.time_window = time_window
        self.repeated_threshold = repeated_threshold
        self.cross_user_threshold = cross_user_threshold
        self.user_messages = defaultdict(lambda: defaultdict(lambda: deque()))
        self.chat_messages = defaultdict(lambda: deque(maxlen=20))
        self.last_message = defaultdict(str)

    def detect_spam(self, user_id, chat_id, message, message_id):
        current_time = time.time()
        user_history = self.user_messages[chat_id][user_id]
        user_history.append((current_time, message, message_id))
        while user_history and current_time - user_history[0][0] > self.time_window:
            user_history.popleft()

        if message == self.last_message[chat_id]:
            return True

        if len(user_history) > self.max_messages:
            unique_messages = set(msg for _, msg, _ in user_history)
            if len(unique_messages) > 3:
                return True

        repeated_count = sum(1 for _, msg, _ in user_history if msg == message)
        if repeated_count >= self.repeated_threshold:
            return True

        self.chat_messages[chat_id].append((user_id, message))
        cross_user_count = sum(
            1
            for u_id, msg in self.chat_messages[chat_id]
            if msg == message and u_id != user_id
        )
        if cross_user_count >= self.cross_user_threshold:
            return True

        self.last_message[chat_id] = message

        return False

    async def remove_messages(self, chat_id, message_id):
        try:
            await self.app.delete_messages(chat_id, message_id)
        except Exception as e:
            print(f"Gagal menghapus pesan: {e}")
