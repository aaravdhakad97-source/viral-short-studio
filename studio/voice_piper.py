"""Speaks text files into WAV files with Piper, a free open-source voice (Linux, Mac and Windows).
Usage: python3 studio/voice_piper.py <model.onnx> <jobs file> [length scale] [speaker]
The jobs file has one "text-file<TAB>wav-file" pair per line.
Length scale above 1 speaks slower (1.35 matches the pace of the Windows voice).
Speaker is a name from the model's speaker_id_map (the LibriTTS-R model has 904); leave it out for the default."""
import sys
import wave

try:  # piper-tts 1.4 and later
    from piper_tts import PiperVoice, SynthesisConfig
except ImportError:
    from piper import PiperVoice
    try:
        from piper import SynthesisConfig
    except ImportError:
        SynthesisConfig = None

voice = PiperVoice.load(sys.argv[1])
scale = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
speaker_name = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] else None
speaker_id = None
if speaker_name is not None:
    speaker_map = getattr(voice.config, "speaker_id_map", None) or {}
    if speaker_name not in speaker_map:
        sys.exit(f"unknown speaker {speaker_name!r} for this voice model")
    speaker_id = speaker_map[speaker_name]


def speak(text, out):
    if hasattr(voice, "synthesize_wav"):  # piper-tts 1.3 and later
        if SynthesisConfig is not None:
            voice.synthesize_wav(text, out, syn_config=SynthesisConfig(length_scale=scale, speaker_id=speaker_id))
        else:
            voice.synthesize_wav(text, out)
    else:  # piper-tts 1.2
        voice.synthesize(text, out, length_scale=scale, speaker_id=speaker_id)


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
