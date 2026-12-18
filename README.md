# 🦦 La Nutria Roja

Vídeos cortos automáticos de «Un día como hoy» para TikTok, YouTube Shorts e Instagram Reels.

**Cada domingo**, en cuanto el atajo del iPhone entrega los guiones de ChatGPT (GitHub Actions, gratis):
1. Busca en Wikipedia los hechos de cada día de la semana.
2. Los guiones los escribe ChatGPT; si falta alguno, una IA gratuita (Gemini, plan gratis) escribe el guion solo con datos de la fuente; otra pasada verifica que no se inventa nada.
3. Fotos reales y libres de Wikimedia Commons, voz neuronal (edge-tts), subtítulos palabra a palabra y montaje con ffmpeg.
4. **Control de calidad**: si el audio tiene saltos o silencios, la imagen sale negra o la duración no cuadra, se rehace; si sigue mal, no se publica.
5. Los vídeos se sirven desde GitHub Pages (rama `media`) y se programan en **Buffer**, uno al día: 13:30 en TikTok e Instagram; en YouTube, de 13:30 a 15:55, cinco minutos más tarde cada día (límite de Buffer: 1 vídeo cada 24 h, ver `nutria/horario.py`).
6. Solo si algo falla se abre un *issue* → llega por correo.
7. Varios turnos automáticos revisan qué falta y hacen solo eso (`nutria/plan.py`). Pruebas: `python -m pytest -q tests`.

Lanzar a mano: pestaña **Actions → Tirada semanal → Run workflow**.

Secretos necesarios: `BUFFER_API_KEY`, `GEMINI_API_KEY`.

Fuente tipográfica: Anton (SIL Open Font License, ver `assets/OFL-Anton.txt`). Fotos: Wikimedia Commons (autor y licencia en cada publicación).
