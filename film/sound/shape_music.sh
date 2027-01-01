# bash shape_music.sh <free track> <lyria track> <out folder>   Both beds dip 6 dB while he is in pain, so the heartbeat stands out; Lyria's louder middle is brought back level. Then mix_music.py.
set -e; dip="1-0.5*between(t,38,48.4)*min(1,min((t-38)/1.5,(48.4-t)/1.5))"
ffmpeg -v error -y -i "$1" -i "$1" -filter_complex "[0:a][1:a]acrossfade=d=3,volume='$dip':eval=frame,apad=pad_dur=1[a]" -map "[a]" -t 200 -ar 48000 "$3/free-shaped.wav"
ffmpeg -v error -y -i "$2" -af "volume='$dip':eval=frame,volume='1-0.4*between(t,77,152)*min(1,min((t-77)/4,(152-t)/4))':eval=frame,apad=pad_dur=11" -ar 48000 "$3/lyria-shaped.wav"
