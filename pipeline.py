import argparse
import json
import logging
import os
import time
from typing import Any, Dict, List

from crews import get_pipeline_stages


class PipelineOrchestrator:
    """Run multiple CrewAI stages with retry, checkpoint, and resume support."""

    def __init__(
        self,
        stages: List[Dict[str, Any]],
        checkpoint_path: str = "checkpoint.json",
        max_retries: int = 3,
        base_delay_seconds: int = 2,
        log_file: str = "output.txt",
    ) -> None:
        self.stages = stages
        self.checkpoint_path = checkpoint_path
        self.max_retries = max_retries
        self.base_delay_seconds = base_delay_seconds
        self.log_file = log_file
        self.logger = self._build_logger(log_file)

    def _build_logger(self, log_file: str) -> logging.Logger:
        logger = logging.getLogger("pipeline_orchestrator")
        logger.setLevel(logging.INFO)
        logger.propagate = False

        # Recreate handlers each time to avoid stale file handles when
        # multiple orchestrator instances run in the same Python process.
        for handler in list(logger.handlers):
            logger.removeHandler(handler)
            handler.close()

        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)

        file_handler = logging.FileHandler(log_file, mode="w", encoding="utf-8")
        file_handler.setFormatter(formatter)

        logger.addHandler(stream_handler)
        logger.addHandler(file_handler)
        return logger

    def _load_checkpoint(self) -> Dict[str, str]:
        if not os.path.exists(self.checkpoint_path):
            return {}

        with open(self.checkpoint_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("Checkpoint file must contain a JSON object.")
            return {str(k): str(v) for k, v in data.items()}

    def _save_checkpoint(self, state: Dict[str, str]) -> None:
        with open(self.checkpoint_path, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=True)

    def _log_stage_output(self, stage_name: str, output_text: str, source: str) -> None:
        self.logger.info("Stage '%s' output (%s):\n%s", stage_name, source, output_text)

    def _close_logger_handlers(self) -> None:
        for handler in list(self.logger.handlers):
            self.logger.removeHandler(handler)
            handler.close()

    def run(self, initial_inputs: Dict[str, Any]) -> Dict[str, str]:
        if not self.logger.handlers:
            self.logger = self._build_logger(self.log_file)

        try:
            state = self._load_checkpoint()
            current_inputs = dict(initial_inputs)

            for stage in self.stages:
                stage_name = str(stage["name"])
                crew = stage["crew"]

                if stage_name in state:
                    self.logger.info("Stage '%s' skipped (already in checkpoint).", stage_name)
                    self._log_stage_output(stage_name, state[stage_name], "from checkpoint")
                    current_inputs["previous_result"] = state[stage_name]
                    continue

                self.logger.info("Stage '%s' started.", stage_name)
                stage_result = self._run_stage_with_retry(stage_name, crew, current_inputs)
                state[stage_name] = stage_result
                self._save_checkpoint(state)
                self.logger.info("Stage '%s' completed and checkpoint saved.", stage_name)
                self._log_stage_output(stage_name, stage_result, "generated")

                current_inputs["previous_result"] = stage_result

            self.logger.info("Pipeline completed successfully.")
            return state
        finally:
            self._close_logger_handlers()

    def _run_stage_with_retry(
        self, stage_name: str, crew: Any, inputs: Dict[str, Any]
    ) -> str:
        last_error: Exception | None = None

        for attempt in range(1, self.max_retries + 1):
            try:
                self.logger.info(
                    "Stage '%s' attempt %d/%d.",
                    stage_name,
                    attempt,
                    self.max_retries,
                )
                result = crew.kickoff(inputs=inputs)
                return str(result)
            except Exception as exc:  # pylint: disable=broad-except
                last_error = exc
                self.logger.error(
                    "Stage '%s' failed on attempt %d/%d: %s",
                    stage_name,
                    attempt,
                    self.max_retries,
                    exc,
                )

                if attempt < self.max_retries:
                    sleep_seconds = self.base_delay_seconds * (2 ** (attempt - 1))
                    self.logger.info(
                        "Retrying stage '%s' in %d second(s).",
                        stage_name,
                        sleep_seconds,
                    )
                    time.sleep(sleep_seconds)

        raise RuntimeError(
            f"Stage '{stage_name}' failed after {self.max_retries} retries."
        ) from last_error


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the CrewAI orchestration pipeline.")
    parser.add_argument(
        "--topic",
        type=str,
        default="AI agents in software engineering education",
        help="Topic sent to the first crew stage.",
    )
    parser.add_argument(
        "--checkpoint",
        type=str,
        default="checkpoint.json",
        help="Path to the checkpoint JSON file.",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=3,
        help="Maximum retries per stage.",
    )
    parser.add_argument(
        "--delay",
        type=int,
        default=2,
        help="Base retry delay in seconds (uses exponential backoff).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    stages = get_pipeline_stages()

    orchestrator = PipelineOrchestrator(
        stages=stages,
        checkpoint_path=args.checkpoint,
        max_retries=args.retries,
        base_delay_seconds=args.delay,
        log_file="output.txt",
    )

    results = orchestrator.run(initial_inputs={"topic": args.topic})
    print(json.dumps(results, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
