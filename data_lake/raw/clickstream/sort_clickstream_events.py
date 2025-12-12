import json
from pathlib import Path
from typing import Any, Dict, List


def load_events(file_path: Path) -> List[Dict[str, Any]]:
    """Load line-delimited JSON clickstream events from a file."""
    events: List[Dict[str, Any]] = []
    with file_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            events.append(json.loads(line))
    return events


def save_events(file_path: Path, events: List[Dict[str, Any]]) -> None:
    """Save clickstream events as line-delimited JSON."""
    with file_path.open("w", encoding="utf-8") as f:
        for event in events:
            json.dump(event, f, ensure_ascii=False)
            f.write("\n")


def sort_events_by_session_and_time(
    events: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Sort events by session_id and event_timestamp."""
    return sorted(
        events,
        key=lambda e: (
            e.get("session_id", ""),
            e.get("event_timestamp", ""),
        ),
    )


def main() -> None:
    """Sort clickstream events by session_id and event_timestamp.

    Reads `events.json` (NDJSON: 1 JSON por linha) no diretório atual
    e grava o resultado ordenado em `events_sorted.json`.
    """
    base_dir = Path(__file__).resolve().parent
    input_path = base_dir / "events.json"
    output_path = base_dir / "events_sorted.json"

    if not input_path.exists():
        raise FileNotFoundError(f"Arquivo de entrada não encontrado: {input_path}")

    events = load_events(input_path)
    sorted_events = sort_events_by_session_and_time(events)
    save_events(output_path, sorted_events)


if __name__ == "__main__":
    main()


