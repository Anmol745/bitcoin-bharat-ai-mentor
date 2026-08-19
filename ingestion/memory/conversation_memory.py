class ConversationMemory:
    """
    In-process, in-memory chat history. Lives only as long as the
    server process runs — resets on restart. Easy to replace later
    with Redis or PostgreSQL: same three methods, different backend.
    """

    def __init__(self, max_turns: int = 5):
        self.max_turns = max_turns
        self._sessions = {}  # session_id -> list of {role, content}

    def add_turn(self, session_id: str, role: str, content: str):
        if session_id not in self._sessions:
            self._sessions[session_id] = []
        self._sessions[session_id].append({"role": role, "content": content})
        # Keep only the last max_turns EXCHANGES (user+assistant pairs)
        self._sessions[session_id] = self._sessions[session_id][-(self.max_turns * 2):]

    def get_history(self, session_id: str) -> list[dict]:
        return self._sessions.get(session_id, [])

    def clear(self, session_id: str):
        self._sessions.pop(session_id, None)