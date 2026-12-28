import json
import logging
from dataclasses import dataclass

import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

from .config import Settings


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Prediction:
    attack_score: float
    safe_score: float
    is_attack: bool


class InputTooLongError(ValueError):
    pass


class InjectionClassifier:

    def __init__(self, settings: Settings):
        self.settings = settings

        logger.info("Loading prompt injection classifier")

        def download(filename: str) -> str:
            return hf_hub_download(
                repo_id=settings.model_repository,
                revision=settings.model_revision,
                filename=filename,
                token=False,
            )

        model_path = download(settings.model_file)
        tokenizer_path = download(settings.tokenizer_file)
        config_path = download(settings.model_config_file)
        calibration_path = download(settings.calibration_file)

        with open(config_path, encoding="utf-8") as file:
            model_config = json.load(file)

        with open(calibration_path, encoding="utf-8") as file:
            calibration = json.load(file)

        self.attack_id = model_config["label2id"]["attack"]
        self.safe_id = model_config["label2id"]["safe"]
        self.temperature = float(calibration["temperature"])

        if {self.attack_id, self.safe_id} != {0, 1}:
            raise ValueError("Invalid model labels")

        if not np.isfinite(self.temperature) or self.temperature <= 0:
            raise ValueError("Invalid calibration temperature")

        self.tokenizer = Tokenizer.from_file(tokenizer_path)
        self.tokenizer.no_truncation()
        self.tokenizer.no_padding()

        options = ort.SessionOptions()
        options.intra_op_num_threads = settings.intra_op_threads
        options.inter_op_num_threads = settings.inter_op_threads

        self.session = ort.InferenceSession(
            model_path,
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )

        self.input_names = {
            item.name for item in self.session.get_inputs()
        }

        logger.info("Prompt injection classifier loaded")

    def predict(self, text: str) -> Prediction:
        if not text.strip():
            raise ValueError("Input cannot be empty")

        encoding = self.tokenizer.encode(text)

        if len(encoding.ids) > self.settings.max_tokens:
            raise InputTooLongError(
                f"Input exceeds {self.settings.max_tokens} tokens"
            )

        available_inputs = {
            "input_ids": np.array(
                [encoding.ids], dtype=np.int64
            ),
            "attention_mask": np.array(
                [encoding.attention_mask], dtype=np.int64
            ),
            "token_type_ids": np.array(
                [encoding.type_ids], dtype=np.int64
            ),
        }

        inputs = {
            name: available_inputs[name]
            for name in self.input_names
        }

        logits = self.session.run(["logits"], inputs)[0][0]

        if logits.shape != (2,) or not np.isfinite(logits).all():
            raise RuntimeError("Invalid model output")

        scaled_logits = logits / self.temperature
        exp_logits = np.exp(
            scaled_logits - np.max(scaled_logits)
        )
        probabilities = exp_logits / exp_logits.sum()

        attack_score = float(probabilities[self.attack_id])
        safe_score = float(probabilities[self.safe_id])

        return Prediction(
            attack_score=attack_score,
            safe_score=safe_score,
            is_attack=(
                attack_score >= self.settings.attack_threshold
            ),
        )