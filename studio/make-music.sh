#!/usr/bin/env bash
# Makes the channel's own "aura" background music from scratch with FFmpeg's tone generator.
# No samples or other people's music are used, so the tracks belong to the channel (see studio/music/MUSIC.txt).
# Usage: bash studio/make-music.sh   (writes studio/music/*.mp3, about 64 seconds each, loopable)
set -euo pipefail
cd "$(dirname "$0")/music"
FF="${FFMPEG_BIN:-ffmpeg}"

# 1. "Silent Storm": slow and cinematic. Sub drone, dark E-minor pad, a heavy boom every 4 s, a lonely bell.
STORM="0.30*sin(2*PI*41.2*t)*(0.8+0.2*sin(2*PI*0.1*t))"
STORM="$STORM+0.07*(sin(2*PI*82.41*t)+sin(2*PI*82.9*t)+0.7*sin(2*PI*98*t)+0.6*sin(2*PI*123.47*t)+0.4*sin(2*PI*164.81*t))*(0.6+0.4*sin(2*PI*t/16))"
STORM="$STORM+0.55*sin(2*PI*(40*mod(t,4)+10*(1-exp(-8*mod(t,4)))))*exp(-3*mod(t,4))"
BELL_F="if(eq(mod(floor((t-2)/8),4),0),659.25,if(eq(mod(floor((t-2)/8),4),1),587.33,if(eq(mod(floor((t-2)/8),4),2),523.25,493.88)))"
STORM="$STORM+gte(t,2)*(0.13*sin(2*PI*$BELL_F*mod(t-2,8))*exp(-1.5*mod(t-2,8))+0.04*sin(4*PI*$BELL_F*mod(t-2,8))*exp(-3*mod(t-2,8)))"

# 2. "Cold Steps": dark phonk feel at 120 bpm. Kick, distorted 808, our own cowbell melody, soft hats.
STEP="mod(floor(t/0.25),16)"
NOTE="if(eq($STEP,0),0,if(eq($STEP,3),3,if(eq($STEP,6),7,if(eq($STEP,8),5,if(eq($STEP,10),3,if(eq($STEP,11),0,if(eq($STEP,14),-2,-99)))))))"
BASS_F="if(eq(mod(floor(t/2),4),2),49,if(eq(mod(floor(t/2),4),3),46.25,41.2))"
COLD="0.65*sin(2*PI*(45*mod(t,1)+5.25*(1-exp(-20*mod(t,1)))))*exp(-6*mod(t,1))"
COLD="$COLD+0.42*tanh(2.2*sin(2*PI*$BASS_F*mod(t,2)))*exp(-1.1*mod(t,2))"
COLD="$COLD+gt($NOTE,-50)*0.07*(sgn(sin(2*PI*587.33*pow(2,$NOTE/12)*mod(t,0.25)))+sgn(sin(2*PI*869.25*pow(2,$NOTE/12)*mod(t,0.25))))*exp(-16*mod(t,0.25))"
COLD="$COLD+0.025*(random(0)*2-1)*exp(-70*mod(t,0.125))"
COLD="$COLD+0.04*(sin(2*PI*164.81*t)+sin(2*PI*196*t)+sin(2*PI*246.94*t))*(0.5+0.5*sin(2*PI*t/8))"

make() {
  local name="$1" expr="$2" echo="$3"
  "$FF" -v error -y -f lavfi -i "aevalsrc='$expr':s=44100:d=64" \
    -af "highpass=f=28,aecho=$echo,afade=t=in:d=1.5,afade=t=out:st=61:d=3,loudnorm=I=-16:TP=-1.5:LRA=11" \
    -ar 44100 -ac 2 -c:a libmp3lame -b:a 192k "$name.mp3"
  echo "made studio/music/$name.mp3"
}
make aura-silent-storm "$STORM" "0.8:0.75:140|420:0.35|0.22"
make aura-cold-steps "$COLD" "0.8:0.6:250:0.18"
