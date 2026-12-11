"""Provider-neutral speech-to-text for app code.

`transcribe()` turns a recording into text with the speech service Atlas set up
in the app's source: Speech-to-Text Chirp 3 on GCP, Amazon Transcribe on AWS and
Azure Speech fast transcription on Azure, each called with the app's own cloud
identity. In a build workspace it transcribes with the Atlas-managed workspace
model instead.
"""

from __future__ import annotations

import os
import uuid

from atlas_runtime.transcription import (
    SpeechConfig,
    recording_format,
    transcribe_aws,
    transcribe_azure,
    transcribe_gcp,
)

from .azure_credential import build_azure_credential
from .gemini_client import transcribe_gemini_audio
from .storage_client import delete_file, open_file, save_file


def _get_required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"{name} is required")
    return value


def _is_workspace_runtime() -> bool:
    return os.environ.get("IS_WORKSPACE", "").strip().lower() == "true"


def transcribe(audio: bytes, media_type: str) -> str:
    """Return the words spoken in `audio`, a recording of type `media_type`.

    Accepts WAV, MP3, FLAC, Ogg, WebM, M4A and AMR recordings, as browsers and
    phones record them, and detects the spoken language. Raises on any other
    format and on a failed transcription. A recording with no speech returns an
    empty string.
    """
    if not audio:
        raise ValueError("audio is empty")
    media_type, extension = recording_format(audio, media_type)
    if _is_workspace_runtime():
        return transcribe_gemini_audio(audio, media_type)
    provider = _get_required_env("CLOUD_PROVIDER").lower()
    config = SpeechConfig.from_environment()
    if provider == "azure":
        credential = build_azure_credential()
        try:
            return transcribe_azure(
                config, credential, audio, "recording" + extension, media_type
            )
        finally:
            credential.close()
    if provider not in {"gcp", "aws"}:
        raise RuntimeError(f"Unsupported CLOUD_PROVIDER: {provider}")

    # GCP and AWS speech services read the recording from the app's own
    # storage and write their result beside it, so both live there only for
    # the call.
    job = uuid.uuid4().hex
    prefix = f".transcription/{job}/"
    key = prefix + "recording" + extension
    bucket = _get_required_env("ATLAS_ARTIFACTS_BUCKET")
    app_prefix = f"apps/{_get_required_env('APP_ID')}/files/"
    results: list[str] = []

    def read(object_key: str) -> bytes | None:
        relative = object_key.removeprefix(app_prefix)
        results.append(relative)
        try:
            return open_file(relative)
        except FileNotFoundError:
            return None

    save_file(key, audio, media_type)
    try:
        if provider == "gcp":
            return transcribe_gcp(
                config,
                f"gs://{bucket}/{app_prefix}{key}",
                f"gs://{bucket}/{app_prefix}{prefix}",
                read,
            )
        return transcribe_aws(
            config,
            job_name=f"atlas-app-{_get_required_env('APP_ID')}-{job}",
            bucket=bucket,
            key=app_prefix + key,
            output_key=app_prefix + prefix + "transcript.json",
            source_id=uuid.UUID(_get_required_env("SOURCE_ID")),
            read=read,
        )
    finally:
        for staged in [key, *results]:
            delete_file(staged)
