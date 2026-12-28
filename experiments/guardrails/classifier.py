import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer


class InjectionClassifier:

    def __init__(
        self,
        model_config: dict,
        files: dict[str, Path],
        runtime: dict,
    ) -> None:

        config = json.loads(files["config"].read_text())

        self.temperature = 1.0

        if "calibration" in files:
            calibration = json.loads(
                files["calibration"].read_text()
            )
            self.temperature = float(calibration["temperature"])

        if not np.isfinite(self.temperature) or self.temperature <= 0:
            raise ValueError("Invalid calibration temperature.")

        self.max_length = model_config["max_tokens"]

        self.attack_id = config["label2id"][
            model_config["attack_label"]
        ]

        self.safe_id = config["label2id"][
            model_config["safe_label"]
        ]

        if {self.attack_id, self.safe_id} != {0, 1}:
            raise ValueError("Expected binary classification labels.")

        self.tokenizer = Tokenizer.from_file(
            str(files["tokenizer"])
        )

        self.tokenizer.no_truncation()
        self.tokenizer.no_padding()

        options = ort.SessionOptions()
        options.intra_op_num_threads = runtime["intra_op_threads"]
        options.inter_op_num_threads = runtime["inter_op_threads"]

        self.session = ort.InferenceSession(
            str(files["model"]),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )

        self.input_names = {
            item.name for item in self.session.get_inputs()
        }

        supported_inputs = {
            "input_ids",
            "attention_mask",
            "token_type_ids",
        }

        if not self.input_names.issubset(supported_inputs):
            raise ValueError("Unsupported model input signature.")

    def predict(self, text: str) -> dict:

        if not text.strip():
            raise ValueError("Input text cannot be empty.")

        encoding = self.tokenizer.encode(text)

        if len(encoding.ids) > self.max_length:
            raise ValueError("Input exceeds model token limit.")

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

        logits = self.session.run(
            ["logits"], inputs
        )[0][0]

        if logits.shape != (2,) or not np.all(np.isfinite(logits)):
            raise ValueError("Invalid model output.")

        scaled_logits = logits / self.temperature

        exp_logits = np.exp(
            scaled_logits - np.max(scaled_logits)
        )

        probabilities = exp_logits / exp_logits.sum()

        return {
            "attack_score": float(probabilities[self.attack_id]),
            "safe_score": float(probabilities[self.safe_id]),
        }