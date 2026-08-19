# voice-cloner-Python-project
A Python voice-cloning project that uses Coqui XTTS-v2 to generate multilingual speech from text in a reference speaker’s voice.
Voice Cloner
Voice Cloner is a Python desktop application that generates natural-sounding speech in a selected speaker’s voice. It uses the Coqui XTTS-v2 multilingual text-to-speech model to analyze a reference WAV recording and synthesize new speech from user-provided text while preserving the speaker’s vocal characteristics.

The application provides a Tkinter graphical interface where users can select a clear reference recording between 10 seconds and 20 minutes, enter the text to be spoken, choose from multiple supported languages, and save the generated speech as a WAV file. It also includes a command-line interface for automated or terminal-based use.

The XTTS-v2 model is loaded lazily and downloaded automatically on first use. GPU acceleration is used automatically when CUDA is available, while CPU processing remains supported. The application performs input validation, displays generation progress, keeps model processing off the GUI thread, and provides clear error messages for missing dependencies, invalid audio files, unsupported languages, and synthesis failures.
