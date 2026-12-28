from pathlib import Path

import onnxruntime as ort
from huggingface_hub import snapshot_download

from download_model import MODEL_ID, MODEL_REVISION


def main() -> None:
    model_dir = Path(
        snapshot_download(
            repo_id=MODEL_ID,
            revision=MODEL_REVISION,
            allow_patterns=[
                "onnx/model_quantized.onnx",
                "tokenizer.json",
                "tokenizer_config.json",
                "special_tokens_map.json",
                "added_tokens.json",
                "config.json",
                "labels.txt",
                "temperature.json",
                "README.md",
            ],
            local_files_only=True,
        )
    )

    print("Model directory:", model_dir)

    # Inspect model configuration and label mapping.
    for filename in [
        "config.json",
        "labels.txt",
        "temperature.json",
        "tokenizer_config.json",
    ]:
        print(f"\n--- {filename} ---")
        print((model_dir / filename).read_text())

    # Limit CPU thread usage.
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1

    # Load the quantized model using CPU.
    session = ort.InferenceSession(
        str(model_dir / "onnx/model_quantized.onnx"),
        sess_options=options,
        providers=["CPUExecutionProvider"],
    )

    print("\n--- Model inputs ---")

    for item in session.get_inputs():
        print(item.name, item.shape, item.type)

    print("\n--- Model outputs ---")

    for item in session.get_outputs():
        print(item.name, item.shape, item.type)

    print("\nModel loaded successfully.")


if __name__ == "__main__":
    main()