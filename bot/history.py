"""История диалога и выбранная модель для каждого пользователя (в памяти процесса)."""

from collections import defaultdict


class ChatStore:
    def __init__(self, default_model: str, history_limit: int) -> None:
        self.default_model = default_model
        self.history_limit = history_limit
        self._history: dict[int, list[dict]] = defaultdict(list)
        self._model: dict[int, str] = {}

    def model(self, user_id: int) -> str:
        return self._model.get(user_id, self.default_model)

    def set_model(self, user_id: int, model: str) -> None:
        self._model[user_id] = model

    def messages(self, user_id: int) -> list[dict]:
        return list(self._history[user_id])

    def add(self, user_id: int, role: str, content) -> None:
        history = self._history[user_id]
        history.append({"role": role, "content": content})
        # Храним последние history_limit сообщений, начиная с реплики пользователя.
        overflow = len(history) - self.history_limit
        if overflow > 0:
            del history[:overflow]
        while history and history[0]["role"] != "user":
            history.pop(0)

    def reset(self, user_id: int) -> None:
        self._history.pop(user_id, None)
