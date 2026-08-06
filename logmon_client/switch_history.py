from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime


@dataclass
class SwitchHistoryItem:
    source_id: str
    previous_connection: str
    new_connection: str
    switched_at: datetime
    status: str = "OK"
    reason: str = "Sin motivo registrado"


class SwitchHistoryPanel:
    def __init__(self, history: Iterable[SwitchHistoryItem]) -> None:
        self.history = list(history)

    def render(self) -> str:
        if not self.history:
            return "No hay switches registrados."

        lines = [
            "===============================================================================================",
            "                            PANEL DE HISTORIAL DE SWITCHES",
            "===============================================================================================",
            (
                f"{'Fuente':<10}"
                f"{'Anterior':<12}"
                f"{'Nueva':<12}"
                f"{'Estado':<10}"
                f"{'Fecha':<20}"
                f"{'Motivo'}"
            ),
            "-" * 95,
            ]

        for item in self.history:
            lines.append(
                f"{item.source_id:<10}"
                f"{item.previous_connection:<12}"
                f"{item.new_connection:<12}"
                f"{item.status:<10}"
                f"{item.switched_at.strftime('%Y-%m-%d %H:%M:%S'):<20}"
                f"{item.reason}"
            )

        return "\n".join(lines)

    def show(self) -> None:
        print(self.render())


def build_demo_switch_history() -> list[SwitchHistoryItem]:
    return [
        SwitchHistoryItem(
            source_id="APP1",
            previous_connection="C3",
            new_connection="C4",
            switched_at=datetime.now(),
            status="OK",
            reason="Cambio de SQL Server a MongoDB",
        ),
        SwitchHistoryItem(
            source_id="APP2",
            previous_connection="C2",
            new_connection="C1",
            switched_at=datetime.now(),
            status="OK",
            reason="Cambio de PostgreSQL a MariaDB",
        ),
        SwitchHistoryItem(
            source_id="SIS3",
            previous_connection="C1",
            new_connection="C5",
            switched_at=datetime.now(),
            status="OK",
            reason="Cambio de MariaDB a Redis",
        ),
    ]


def show_switch_history_panel() -> None:
    history = build_demo_switch_history()
    panel = SwitchHistoryPanel(history)
    panel.show()


if __name__ == "__main__":
    show_switch_history_panel()
