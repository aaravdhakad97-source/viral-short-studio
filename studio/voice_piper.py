"""Speaks text files into WAV files with Piper, a free open-source voice (Linux and Mac).
Usage: python3 studio/voice_piper.py <model.onnx> <jobs file> [length scale]
The jobs file has one "text-file<TAB>wav-file" pair per line.
Length scale above 1 speaks slower (1.35 matches the pace of the Windows voice)."""
import sys
import wave

from piper import PiperVoice

voice = PiperVoice.load(sys.argv[1])
scale = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0


def speak(text, out):
    if hasattr(voice, "synthesize_wav"):  # piper-tts 1.3 and later
        try:
            from piper import SynthesisConfig
            voice.synthesize_wav(text, out, syn_config=SynthesisConfig(length_scale=scale))
        except ImportError:
            voice.synthesize_wav(text, out)
    else:  # piper-tts 1.2
        voice.synthesize(text, out, length_scale=scale)


with open(sys.argv[2], encoding="utf-8") as jobs:
    for line in jobs:
        line = line.rstrip("\n")
        if not line:
            continue
        text_file, wav_file = line.split("\t")
        with open(text_file, encoding="utf-8") as f:
            text = f.read()
        with wave.open(wav_file, "wb") as out:
            speak(text, out)
