import json
import os
import re
import tempfile

from pathlib import Path
from typing import Any


RESULTS_DIR = Path(__file__).resolve().parent / "results"


class ExperimentStorage:
    """Persistent storage for experiment executions and evaluations."""

    def __init__(self, experiment_id: str):

        self.validate_identifier(experiment_id)

        self.experiment_id = experiment_id

        self.experiment_dir = RESULTS_DIR / experiment_id

        self.executions_dir = self.experiment_dir / "executions"
        self.evaluations_dir = self.experiment_dir / "evaluations"

        self.metadata_path = self.experiment_dir / "metadata.json"

        self.executions_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.evaluations_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

    @staticmethod
    def validate_identifier(identifier: str) -> None:
        """Prevent invalid identifiers and path traversal."""

        if not re.fullmatch(
            r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,99}",
            identifier,
        ):
            raise ValueError("Invalid experiment or case identifier.")

    @staticmethod
    def write_json(
        path: Path,
        data: dict[str, Any],
    ) -> None:
        """Write JSON atomically to protect existing results."""

        temporary_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=path.parent,
                prefix=".tmp-",
                suffix=".json",
                delete=False,
            ) as file:

                temporary_path = Path(file.name)

                json.dump(
                    data,
                    file,
                    ensure_ascii=False,
                    indent=2,
                    allow_nan=False,
                )

                file.flush()
                os.fsync(file.fileno())

            os.replace(temporary_path, path)

        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

    @staticmethod
    def read_json(
        path: Path,
    ) -> dict[str, Any] | None:

        if not path.exists():
            return None

        with path.open(encoding="utf-8") as file:
            return json.load(file)

    def save_metadata(
        self,
        metadata: dict[str, Any],
    ) -> None:

        self.write_json(
            self.metadata_path,
            metadata,
        )

    def load_metadata(self) -> dict[str, Any] | None:

        return self.read_json(self.metadata_path)

    def save_execution(
        self,
        case_id: str,
        data: dict[str, Any],
    ) -> None:

        self.validate_identifier(case_id)

        self.write_json(
            self.executions_dir / f"{case_id}.json",
            data,
        )

    def load_execution(
        self,
        case_id: str,
    ) -> dict[str, Any] | None:

        self.validate_identifier(case_id)

        return self.read_json(
            self.executions_dir / f"{case_id}.json"
        )

    def save_evaluation(
        self,
        case_id: str,
        data: dict[str, Any],
    ) -> None:

        self.validate_identifier(case_id)

        self.write_json(
            self.evaluations_dir / f"{case_id}.json",
            data,
        )

    def load_evaluation(
        self,
        case_id: str,
    ) -> dict[str, Any] | None:

        self.validate_identifier(case_id)

        return self.read_json(
            self.evaluations_dir / f"{case_id}.json"
        )

    def list_execution_ids(self) -> list[str]:

        return sorted(
            path.stem
            for path in self.executions_dir.glob("*.json")
            if not path.name.startswith(".")
        )

    def list_evaluation_ids(self) -> list[str]:

        return sorted(
            path.stem
            for path in self.evaluations_dir.glob("*.json")
            if not path.name.startswith(".")
        )