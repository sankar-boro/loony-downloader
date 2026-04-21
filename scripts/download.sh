#!/bin/bash

URL="https://www.youtube.com/watch?v=eI4an8aSsgw&list=PLDmdZxNm54tCSviGGXW3XHxIuPN7Evf-4&index=2"

python download.py "$URL" -q "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720]"

mv ./downloads/* ~/Videos/