"""Voice cloning and text-to-speech backend. :D

This module uses Coqui XTTS-v2. The model is loaded lazily because it is large
and downloads its weights the first time it is used.

you must use [python .venv\VC_gui.py] in the terminal cuz there is some kind of problem with the interpreter :D  
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import wave
from pathlib import Path
from typing import Optional


MODEL_NAME = "tts_models/multilingual/multi-dataset/xtts_v2"
SUPPORTED_LANGUAGES = {
	"ar", "zh-cn", "cs", "nl", "en", "fr", "de", "hi", "hu", "it",
	"ja", "ko", "pl", "pt", "ru", "es", "tr", "uk", "vi",
}
_FFMPEG_DLL_DIRECTORIES: list[object] = []


class VoiceClonerError(Exception):
	"""Raised when voice-cloning setup or synthesis fails."""


class VoiceCloner:
	"""Load XTTS-v2 and synthesize speech in a reference speaker's voice."""

	def __init__(self, model_name: str = MODEL_NAME, use_gpu: Optional[bool] = None):
		self.model_name = model_name
		self.use_gpu = use_gpu
		self._tts = None

	@property
	def is_loaded(self) -> bool:
		return self._tts is not None

	def load_model(self) -> None:
		"""Load the model, downloading it automatically on first use."""
		if self._tts is not None:
			return
		_configure_ffmpeg()

		try:
			import torch
			from TTS.api import TTS
		except ModuleNotFoundError as error:
			raise VoiceClonerError(
				f"Coqui TTS dependency '{error.name}' is unavailable. "
				"In the project .venv, run: "
				"pip install coqui-tts[codec] torch torchaudio. "
				f"Details: {error}"
			) from error
		except ImportError as error:
			raise VoiceClonerError(
				"Coqui TTS could not be imported. This usually means the GUI is using "
				f"the wrong Python interpreter ({sys.executable}). Run the GUI with "
				".venv\\Scripts\\python.exe. Details: "
				f"{error}"
			) from error

		gpu = torch.cuda.is_available() if self.use_gpu is None else self.use_gpu
		if gpu and not torch.cuda.is_available():
			raise VoiceClonerError("GPU mode was requested, but CUDA is unavailable.")

		try:
			self._tts = TTS(self.model_name, progress_bar=True, gpu=gpu)
		except Exception as error:
			raise VoiceClonerError(f"Could not load the TTS model: {error}") from error

	@staticmethod
	def validate_reference_audio(reference_wav: str | os.PathLike[str]) -> Path:
		"""Validate that the reference is an existing, readable WAV file."""
		path = Path(reference_wav).expanduser().resolve()
		if not path.is_file():
			raise VoiceClonerError(f"Reference audio was not found: {path}")
		if path.suffix.lower() != ".wav":
			raise VoiceClonerError("The reference audio must have a .wav extension.")

		try:
			with wave.open(str(path), "rb") as wav_file:
				if wav_file.getnframes() == 0:
					raise VoiceClonerError("The reference WAV file contains no audio.")
		except (wave.Error, OSError) as error:
			raise VoiceClonerError(f"The reference file is not a readable WAV: {error}") from error
		return path

	def synthesize(
		self,
		text: str,
		reference_wav: str | os.PathLike[str],
		output_path: str | os.PathLike[str] = "cloned_voice.wav",
		language: str = "en",
	) -> Path:
		"""Generate speech from ``text`` using the voice in ``reference_wav``."""
		if not text or not text.strip():
			raise VoiceClonerError("Text to speak cannot be empty.")

		language = language.strip().lower()
		if language not in SUPPORTED_LANGUAGES:
			supported = ", ".join(sorted(SUPPORTED_LANGUAGES))
			raise VoiceClonerError(f"Unsupported language '{language}'. Choose: {supported}")

		reference_path = self.validate_reference_audio(reference_wav)
		output = Path(output_path).expanduser().resolve()
		output.parent.mkdir(parents=True, exist_ok=True)
		self.load_model()
		assert self._tts is not None

		try:
			self._tts.tts_to_file(
				text=text.strip(),
				speaker_wav=[str(reference_path)],
				language=language,
				file_path=str(output),
			)
		except Exception as error:
			raise VoiceClonerError(f"Speech generation failed: {error}") from error
		return output


def _configure_ffmpeg() -> None:
	"""Make shared FFmpeg DLLs discoverable by TorchCodec on Windows."""
	if os.name != "nt":
		return

	ffmpeg_path = shutil.which("ffmpeg")
	ffmpeg_directories = []
	if ffmpeg_path:
		ffmpeg_directories.append(Path(ffmpeg_path).resolve().parent)

	winget_packages = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages"
	if winget_packages.is_dir():
		for executable in winget_packages.glob("Gyan.FFmpeg.Shared*/**/bin/ffmpeg.exe"):
			ffmpeg_directories.append(executable.parent)

	for directory in dict.fromkeys(ffmpeg_directories):
		os.environ["PATH"] = f"{directory}{os.pathsep}{os.environ.get('PATH', '')}"
		try:
			_FFMPEG_DLL_DIRECTORIES.append(os.add_dll_directory(str(directory)))
		except (AttributeError, OSError):
			continue


def run_interactive() -> None:
	"""Run a simple terminal interface suitable for testing before a GUI exists."""
	print("Voice Cloner (XTTS-v2)")
	print("The first synthesis downloads the model and may take several minutes.")
	reference_wav = input("Path to reference .wav file: ").strip().strip('"')
	text = input("Text to speak: ").strip()
	language = input("Language code [en]: ").strip() or "en"
	output_path = input("Output WAV path [cloned_voice.wav]: ").strip() or "cloned_voice.wav"

	try:
		output = VoiceCloner().synthesize(text, reference_wav, output_path, language)
	except VoiceClonerError as error:
		print(f"Error: {error}")
		return
	print(f"Saved cloned speech to: {output}")


def main() -> None:
	parser = argparse.ArgumentParser(description="Clone a voice and generate speech from text.")
	parser.add_argument("--reference", help="Path to a reference .wav file")
	parser.add_argument("--text", help="Text to synthesize")
	parser.add_argument("--output", default="cloned_voice.wav", help="Output WAV path")
	parser.add_argument("--language", default="en", help="XTTS language code")
	args = parser.parse_args()

	if not args.reference and not args.text:
		run_interactive()
		return
	if not args.reference or not args.text:
		parser.error("--reference and --text must be provided together")

	try:
		output = VoiceCloner().synthesize(args.text, args.reference, args.output, args.language)
	except VoiceClonerError as error:
		parser.error(str(error))
	print(f"Saved cloned speech to: {output}")


if __name__ == "__main__":
	main()
