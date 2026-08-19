"""Desktop GUI for the voice cloning backend. COOL stuff eh
you must use [python .venv\VC_gui.py] in the terminal cuz there is some kind of problem with the interpreter :D  
"""

from __future__ import annotations

import queue
import os
import sys
import threading
import wave
from pathlib import Path
from tkinter import END, DISABLED, NORMAL, StringVar, Tk, filedialog, messagebox
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText


PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROJECT_PYTHON = Path(__file__).resolve().parent / "Scripts" / "python.exe"


def _restart_with_project_python() -> None:
	"""Ensure the GUI uses the environment containing the TTS dependencies."""
	if sys.executable != str(PROJECT_PYTHON) and PROJECT_PYTHON.is_file():
		os.execv(str(PROJECT_PYTHON), [str(PROJECT_PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]])


if __name__ == "__main__":
	_restart_with_project_python()

if str(PROJECT_ROOT) not in sys.path:
	sys.path.insert(0, str(PROJECT_ROOT))

from voice_cloner_backend import SUPPORTED_LANGUAGES, VoiceCloner, VoiceClonerError


MIN_REFERENCE_SECONDS = 10
MAX_REFERENCE_SECONDS = 20 * 60


class VoiceClonerGUI:
	"""Tkinter interface that keeps synthesis work off the UI thread."""

	def __init__(self, root: Tk):
		self.root = root
		self.root.title("Voice Cloner")
		self.root.geometry("760x650")
		self.root.minsize(680, 580)
		self.root.configure(bg="#f4f1eb")

		self.reference_path = StringVar()
		self.reference_info = StringVar(value="No WAV file selected")
		self.output_path = StringVar(value=str(PROJECT_ROOT / "cloned_voice.wav"))
		self.language = StringVar(value="en")
		self.status = StringVar(value="Ready")
		self.progress_value = StringVar(value="")
		self.result_queue: queue.Queue[tuple[str, object]] = queue.Queue()
		self.cloner = VoiceCloner()

		self._build_styles()
		self._build_layout()

	def _build_styles(self) -> None:
		style = ttk.Style()
		style.theme_use("clam")
		style.configure("App.TFrame", background="#f4f1eb")
		style.configure("Panel.TFrame", background="#ffffff")
		style.configure("Title.TLabel", background="#f4f1eb", foreground="#24313a", font=("Georgia", 25, "bold"))
		style.configure("Subtitle.TLabel", background="#f4f1eb", foreground="#65727a", font=("Segoe UI", 10))
		style.configure("PanelTitle.TLabel", background="#ffffff", foreground="#24313a", font=("Segoe UI", 12, "bold"))
		style.configure("Field.TLabel", background="#ffffff", foreground="#45545d", font=("Segoe UI", 9, "bold"))
		style.configure("Info.TLabel", background="#ffffff", foreground="#65727a", font=("Segoe UI", 9))
		style.configure("Status.TLabel", background="#24313a", foreground="#ffffff", font=("Segoe UI", 9))
		style.configure("Accent.TButton", background="#d56b43", foreground="#ffffff", padding=(18, 9), font=("Segoe UI", 10, "bold"))
		style.map("Accent.TButton", background=[("active", "#b95431"), ("disabled", "#c8bdb7")])
		style.configure("Secondary.TButton", padding=(10, 6), font=("Segoe UI", 9))

	def _build_layout(self) -> None:
		outer = ttk.Frame(self.root, style="App.TFrame", padding=(34, 26, 34, 20))
		outer.pack(fill="both", expand=True)

		title = ttk.Frame(outer, style="App.TFrame")
		title.pack(fill="x", pady=(0, 18))
		ttk_label = ttk.Label(title, text="Voice Cloner", style="Title.TLabel")
		ttk_label.pack(anchor="w")
		ttk_subtitle = ttk.Label(title, text="Create natural speech from a reference recording", style="Subtitle.TLabel")
		ttk_subtitle.pack(anchor="w", pady=(3, 0))

		panel = ttk.Frame(outer, style="Panel.TFrame", padding=24)
		panel.pack(fill="both", expand=True)

		ttk.Label(panel, text="REFERENCE VOICE", style="PanelTitle.TLabel").grid(row=0, column=0, columnspan=3, sticky="w")
		ttk.Label(panel, text="Use a clear WAV recording between 10 seconds and 20 minutes.", style="Info.TLabel").grid(row=1, column=0, columnspan=3, sticky="w", pady=(4, 14))

		self.file_entry = ttk.Entry(panel, textvariable=self.reference_path, state="readonly")
		self.file_entry.grid(row=2, column=0, sticky="ew", padx=(0, 8))
		self.browse_button = ttk.Button(panel, text="Choose WAV", command=self.choose_reference, style="Secondary.TButton")
		self.browse_button.grid(row=2, column=1, sticky="e")
		ttk.Label(panel, textvariable=self.reference_info, style="Info.TLabel").grid(row=3, column=0, columnspan=3, sticky="w", pady=(7, 22))

		ttk.Label(panel, text="TEXT TO SPEECH", style="PanelTitle.TLabel").grid(row=4, column=0, columnspan=3, sticky="w")
		ttk.Label(panel, text="Enter the words you want spoken in the selected voice.", style="Info.TLabel").grid(row=5, column=0, columnspan=3, sticky="w", pady=(4, 9))

		self.text_box = ScrolledText(panel, height=8, wrap="word", undo=True, font=("Segoe UI", 11), bg="#fbfaf8", fg="#24313a", relief="solid", borderwidth=1, padx=10, pady=8)
		self.text_box.grid(row=6, column=0, columnspan=3, sticky="nsew", pady=(0, 18))

		ttk.Label(panel, text="Language", style="Field.TLabel").grid(row=7, column=0, sticky="w")
		self.language_box = ttk.Combobox(panel, textvariable=self.language, values=sorted(SUPPORTED_LANGUAGES), state="readonly", width=14)
		self.language_box.grid(row=8, column=0, sticky="w", pady=(5, 18))

		ttk.Label(panel, text="Save generated speech as", style="Field.TLabel").grid(row=7, column=1, columnspan=2, sticky="w")
		self.output_entry = ttk.Entry(panel, textvariable=self.output_path)
		self.output_entry.grid(row=8, column=1, sticky="ew", padx=(0, 8), pady=(5, 18))
		self.output_button = ttk.Button(panel, text="Browse", command=self.choose_output, style="Secondary.TButton")
		self.output_button.grid(row=8, column=2, sticky="e", pady=(5, 18))

		self.generate_button = ttk.Button(panel, text="Generate Cloned Speech", command=self.generate, style="Accent.TButton")
		self.generate_button.grid(row=9, column=0, columnspan=3, sticky="ew")
		self.progress = ttk.Progressbar(panel, mode="indeterminate")
		self.progress.grid(row=10, column=0, columnspan=3, sticky="ew", pady=(14, 0))

		panel.columnconfigure(0, weight=1)
		panel.columnconfigure(1, weight=3)
		panel.columnconfigure(2, weight=0)
		panel.rowconfigure(6, weight=1)
		self.root.rowconfigure(0, weight=1)

		status_bar = ttk.Label(self.root, textvariable=self.status, style="Status.TLabel", anchor="w", padding=(18, 8))
		status_bar.pack(fill="x", side="bottom")

	def choose_reference(self) -> None:
		path = filedialog.askopenfilename(title="Choose reference voice", filetypes=[("WAV audio", "*.wav"), ("All files", "*.*")])
		if not path:
			return
		try:
			duration = self._wav_duration(path)
		except VoiceClonerError as error:
			messagebox.showerror("Invalid WAV file", str(error))
			return
		if not MIN_REFERENCE_SECONDS <= duration <= MAX_REFERENCE_SECONDS:
			messagebox.showerror("Invalid recording length", "Choose a WAV recording between 10 seconds and 20 minutes.")
			return

		self.reference_path.set(path)
		self.reference_info.set(f"Recording length: {self._format_duration(duration)}")
		self.status.set("Reference voice ready")

	@staticmethod
	def _wav_duration(path: str) -> float:
		try:
			with wave.open(path, "rb") as wav_file:
				frame_rate = wav_file.getframerate()
				frame_count = wav_file.getnframes()
		except (OSError, wave.Error) as error:
			raise VoiceClonerError(f"Could not read the WAV file: {error}") from error
		if frame_rate <= 0 or frame_count <= 0:
			raise VoiceClonerError("The WAV file contains no readable audio.")
		return frame_count / frame_rate

	@staticmethod
	def _format_duration(seconds: float) -> str:
		minutes, remainder = divmod(int(seconds), 60)
		return f"{minutes}:{remainder:02d}"

	def choose_output(self) -> None:
		path = filedialog.asksaveasfilename(title="Save generated speech", defaultextension=".wav", filetypes=[("WAV audio", "*.wav")], initialfile="cloned_voice.wav")
		if path:
			self.output_path.set(path)

	def generate(self) -> None:
		reference = self.reference_path.get()
		text = self.text_box.get("1.0", END).strip()
		output = self.output_path.get().strip()
		if not reference:
			messagebox.showwarning("Reference voice required", "Choose a WAV reference recording first.")
			return
		if not text:
			messagebox.showwarning("Text required", "Enter some text to generate speech.")
			return
		if not output:
			messagebox.showwarning("Output path required", "Choose where to save the generated WAV file.")
			return

		self._set_busy(True)
		self.status.set("Loading model and generating speech... The first run may take several minutes.")
		threading.Thread(target=self._synthesize_in_background, args=(text, reference, output, self.language.get()), daemon=True).start()

	def _synthesize_in_background(self, text: str, reference: str, output: str, language: str) -> None:
		try:
			result = self.cloner.synthesize(text, reference, output, language)
			self.result_queue.put(("success", result))
		except (VoiceClonerError, OSError) as error:
			self.result_queue.put(("error", str(error)))
		finally:
			self.root.after(100, self._finish_generation)

	def _finish_generation(self) -> None:
		self._set_busy(False)
		try:
			result_type, result = self.result_queue.get_nowait()
		except queue.Empty:
			return
		if result_type == "success":
			self.status.set(f"Saved generated speech: {result}")
			messagebox.showinfo("Speech generated", f"Your cloned speech was saved to:\n{result}")
		else:
			self.status.set("Generation failed")
			messagebox.showerror("Generation failed", str(result))

	def _set_busy(self, busy: bool) -> None:
		state = DISABLED if busy else NORMAL
		self.generate_button.configure(state=state)
		self.browse_button.configure(state=state)
		self.output_button.configure(state=state)
		self.language_box.configure(state="disabled" if busy else "readonly")
		if busy:
			self.progress.start(12)
		else:
			self.progress.stop()


def main() -> None:
	root = Tk()
	VoiceClonerGUI(root)
	root.mainloop()


if __name__ == "__main__":
	main()
