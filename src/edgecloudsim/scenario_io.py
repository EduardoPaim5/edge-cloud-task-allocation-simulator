from __future__ import annotations

import json
from pathlib import Path

from edgecloudsim.models import Scenario, scenario_from_dict


def load_scenario(path: str | Path) -> Scenario:
    with Path(path).open(encoding="utf-8") as file:
        return scenario_from_dict(json.load(file))
