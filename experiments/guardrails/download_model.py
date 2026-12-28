from pathlib import Path

from huggingface_hub import hf_hub_download


def download_model(
    model_config: dict,
    model_format: str,
) -> dict[str, Path]:

    files = {
        "model": model_config["formats"][model_format],
        "tokenizer": model_config["tokenizer_file"],
        "config": model_config["config_file"],
    }

    if model_config.get("calibration_file"):
        files["calibration"] = model_config["calibration_file"]

    return {
        name: Path(
            hf_hub_download(
                repo_id=model_config["repository"],
                revision=model_config["revision"],
                filename=filename,
                token=False,
            )
        )
        for name, filename in files.items()
    }