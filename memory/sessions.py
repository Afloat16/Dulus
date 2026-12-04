"""Historical session search utility."""
from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime
from config import DAILY_DIR, SESSION_HIST_FILE

def search_session_history(query: str, max_results: int = 5) -> list[dict]:
    """Search for a query string across historical session logs.
    
    Checks both history.json (master) and daily/ copier directories.
    Returns list of hits: {session_id, saved_at, hits: [{role, content_snippet}]}.
    """
    query = query.strip().lower()
    if not query or max_results <= 0:
        return []
    sessions_by_id: dict[str, dict] = {}

    def add_session(record: object) -> None:
        if not isinstance(record, dict):
            return
        sid = record.get("session_id")
        if not isinstance(sid, str) or not sid or not isinstance(record.get("messages"), list):
            return
        previous = sessions_by_id.get(sid)
        if previous is None or str(record.get("saved_at", "")) > str(previous.get("saved_at", "")):
            sessions_by_id[sid] = record

    def add_history(data: object) -> None:
        if isinstance(data, dict) and isinstance(data.get("sessions"), list):
            for record in data["sessions"]:
                add_session(record)

    # 1. Load history.json (master file)
    if SESSION_HIST_FILE.exists():
        try:
            data = json.loads(SESSION_HIST_FILE.read_text(encoding="utf-8", errors="replace"))
            add_history(data)
        except Exception:
            pass
    
    # WSL Fallback: If in WSL and history is empty, check Windows home host
    import sys
    if not sessions_by_id and sys.platform == "linux" and Path("/mnt/c").exists():
        # Heuristic: try common Windows user paths
        # This is a bit of a hack but helpful for users running in WSL
        # who didn't symlink their .dulus folder yet.
        try:
            # Try to find a .dulus directory in any user folder on C:
            c_users = Path("/mnt/c/Users")
            for udir in c_users.iterdir():
                if not udir.is_dir(): continue
                win_hist = udir / ".dulus" / "sessions" / "history.json"
                if win_hist.exists():
                    data = json.loads(win_hist.read_text(encoding="utf-8", errors="replace"))
                    add_history(data)
                    break
        except Exception:
            pass

    # 2. Merge daily copies by their payload IDs. A daily save may be newer
    # than history.json, and session IDs can themselves contain underscores.
    if DAILY_DIR.exists():
        for day_dir in sorted(DAILY_DIR.iterdir(), reverse=True):
            if not day_dir.is_dir():
                continue
            for session_file in sorted(day_dir.glob("session_*.json"), reverse=True):
                try:
                    s_data = json.loads(session_file.read_text(encoding="utf-8", errors="replace"))
                    add_session(s_data)
                except Exception:
                    continue

    # 3. Perform search — NEWEST sessions first, token-based matching
    import re
    q_tokens = [t for t in re.split(r"\W+", query) if len(t) > 2]
    if not q_tokens:
        q_tokens = [query] if query else []
    if not q_tokens:
        return []
    # Require a majority of tokens (at least half, min 1) so multi-word
    # queries still hit even if one word is missing from the message.
    min_hits = max(1, (len(q_tokens) + 1) // 2)

    # Search most recent sessions first (this is where answers usually live)
    all_sessions = sorted(
        sessions_by_id.values(), key=lambda s: str(s.get("saved_at", "")), reverse=True
    )

    results = []
    for sess in all_sessions:
        session_id = sess.get("session_id", "unknown")
        saved_at   = sess.get("saved_at", "unknown")
        messages   = sess.get("messages", [])

        session_hits = []
        best_score = 0
        for msg in messages:
            if not isinstance(msg, dict):
                continue
            content = msg.get("content", "")
            if not isinstance(content, str):
                continue

            low = content.lower()
            matched = [t for t in q_tokens if t in low]
            # Accept: full literal phrase OR majority of query tokens
            if query in low or len(matched) >= min_hits:
                anchor = query if query in low else matched[0]
                # Extract snippet around the first matched token
                start = max(0, low.find(anchor) - 60)
                end   = min(len(content), start + 200)
                snippet = content[start:end].replace("\n", " ")
                if start > 0: snippet = "..." + snippet
                if end < len(content): snippet += "..."

                score = len(q_tokens) + 1 if query in low else len(matched)
                best_score = max(best_score, score)
                session_hits.append({
                    "role": msg.get("role"),
                    "snippet": snippet,
                    "_score": score,
                })

        if session_hits:
            # Best-matching hits first within the session
            session_hits.sort(key=lambda h: h["_score"], reverse=True)
            for h in session_hits:
                h.pop("_score", None)
            results.append({
                "session_id": session_id,
                "saved_at": saved_at,
                "hits": session_hits[:3],  # limit hits per session to avoid bloat
                "_score": best_score,
            })
            # Early exit: sessions are newest-first, once we have enough
            # strong matches there is no need to scan ancient history.
            if len(results) >= max_results * 3:
                break

    # Rank: match quality first, then recency (both already newest-first)
    results.sort(key=lambda x: (x["_score"], str(x["saved_at"])), reverse=True)
    for r in results:
        r.pop("_score", None)
    return results[:max_results]
