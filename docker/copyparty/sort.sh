#!/bin/sh
f="$1"
case "$f" in */drop/*) ;; *) exit 0 ;; esac
r="${f%%/drop/*}"; n="${f##*/}"; e=$(printf '%s' "${n##*.}" | tr 'A-Z' 'a-z')
case "$e" in
  mkv|mp4|m4v|avi|mov|webm) d=movies ;;
  mp3|flac|m4a|ogg|opus|wav) d=music ;;
  torrent) d=torrents ;;
  *) d=files ;;
esac
mkdir -p "$r/sorted/$d"
t="$r/sorted/$d/$n"; [ -e "$t" ] && t="$r/sorted/$d/$(date +%s)-$n"
mv -- "$f" "$t"
