# Speaks text files into WAV files with a built-in Windows voice, all in one PowerShell start.
# STUDIO_JOBS names a file with one "text-file<TAB>wav-file" pair per line.
# Paths come in through environment variables and files, so no text is ever parsed as a command.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
if ($env:STUDIO_VOICE) { $synth.SelectVoice($env:STUDIO_VOICE) }
$synth.Rate = [int]($env:STUDIO_VOICE_RATE)
$format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(44100, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
foreach ($line in [System.IO.File]::ReadAllLines($env:STUDIO_JOBS)) {
  if (-not $line) { continue }
  $pair = $line -split "`t"
  $synth.SetOutputToWaveFile($pair[1], $format)
  $synth.Speak([System.IO.File]::ReadAllText($pair[0]))
  $synth.SetOutputToNull()
}
$synth.Dispose()
