"""Deterministic offline browser-form environment with an accessibility-tree observation."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Observation:
    page: str
    controls: tuple[str, ...]
    selected: str | None
    report_format: str
    finished: bool


class ExportSettings:
    """Change the export format in a synthetic two-page UI within six actions."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> Observation:
        self.page = "overview"
        self.selected: str | None = None
        self.report_format = "csv"
        self.steps = 0
        return self.observe()

    def observe(self) -> Observation:
        done = self.page == "saved" or self.steps >= 6
        controls = (
            ()
            if done
            else (
                ("open settings",)
                if self.page == "overview"
                else ("select csv", "select json", "save", "back")
            )
        )
        return Observation(self.page, controls, self.selected, self.report_format, done)

    def step(self, action: str) -> Observation:
        state = self.observe()
        if state.finished:
            raise ValueError("Episode has ended")
        self.steps += 1
        if action not in state.controls:
            return self.observe()
        if action == "open settings":
            self.page = "settings"
            self.selected = self.report_format
        elif action == "back":
            self.page, self.selected = "overview", None
        elif action == "save":
            assert self.selected is not None
            self.page, self.report_format = "saved", self.selected
        else:
            self.selected = action.removeprefix("select ")
        return self.observe()

    def success(self) -> bool:
        return self.page == "saved" and self.report_format == "json"
