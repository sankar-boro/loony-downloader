#!/bin/bash

URL="https://www.youtube.com/watch?v=V_xro1bcAuA&t=10311s"

python download.py "$URL" -q "bestvideo[height=1080][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best"

mv ./downloads/* ~/Videos/