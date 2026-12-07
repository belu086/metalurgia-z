@echo off
REM Uso: herramientas\comprimir_video.bat mi_video.mp4
REM Genera app\static\video\hero.mp4 (720p, sin audio) y app\static\img\hero-poster.jpg. Requiere ffmpeg.
if "%~1"=="" (echo Uso: herramientas\comprimir_video.bat archivo_de_video & exit /b 1)
ffmpeg -y -i "%~1" -t 15 -an -vf "scale=-2:720,fps=30" -c:v libx264 -profile:v main -preset slow -crf 28 -pix_fmt yuv420p -movflags +faststart app\static\video\hero.mp4
ffmpeg -y -i app\static\video\hero.mp4 -frames:v 1 -q:v 4 app\static\img\hero-poster.jpg
dir app\static\video\hero.mp4 app\static\img\hero-poster.jpg
