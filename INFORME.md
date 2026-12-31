# 🦦 La Nutria Roja — cómo funciona (y por qué no cuesta nada)

## Qué pasa cada semana, sin que nadie toque nada

| Cuándo (hora de invierno) | Quién | Qué hace |
|---|---|---|
| Sábado 15:00 y domingo 05:00 | GitHub | Deja listos los encargos de la semana siguiente |
| Domingo 20:00 y 20:30 | Atajo del iPhone + ChatGPT | Escribe los 7 guiones de efemérides y los 3 de documentales |
| Nada más llegar el último guion | GitHub | Fabrica las efemérides de la semana y el documental del lunes |
| Domingo 22:07, lunes 01:37 y cada madrugada | GitHub | Red de seguridad: hace solo los días que falten (Gemini, si no hay guion) |
| Martes y jueves, 3 turnos | GitHub | Fabrica el documental del día siguiente |
| Cada día 13:30 | Buffer | Efeméride en TikTok e Instagram |
| Cada día 13:30 | YouTube | Efeméride en YouTube (la sube GitHub por adelantado y YouTube la publica a su hora) |
| Lunes, miércoles y viernes 19:00 | Buffer y YouTube | Documental en las 3 redes de La Nutria Roja y de The Red Otter |

## Qué pasa si algo falla

- **No hay iPhone o falla el atajo:** lo escribe Gemini.
- **GitHub se retrasa:** lo hace otro turno; los documentales se fabrican la víspera.
- **Un día sale mal:** se reintenta cada madrugada solo ese día.
- **Falla una subida a YouTube:** se repite sola en el siguiente turno (4 al día), sin duplicar. Solo hay correo si quedan menos de 6 horas o si Google pide volver a autorizar el canal.

## Coste: 0 €

| Servicio | Plan | Límite gratis | Uso real |
|---|---|---|---|
| GitHub Actions | Repositorio público | Ilimitado | ~40 min/semana |
| GitHub Pages | Gratis | 1 GB | ~200 MB |
| Gemini | Gratis | Cupo diario por modelo y cuenta | ~30 peticiones/semana |
| Buffer | Free | 3 canales, 10 vídeos en cola por canal | 3 canales, 7 en cola |
| API de YouTube | Gratis | 100 subidas al día | ~2 al día |
| Wikipedia, Commons, voz, ffmpeg | Libres | — | — |

## Protecciones

- Si una IA falla, se prueba otro modelo, otra cuenta de Google y una IA de reserva.
- Si un guion trae un dato que no está en Wikipedia, ese día no se publica.
- Si se relanza la tirada, no duplica días que ya están en cola ni pisa sus vídeos.
- El repositorio se mantiene activo solo (GitHub apaga los cron tras 60 días sin cambios).

## Cosas que sí pueden requerir una mano algún día

- Que Buffer pida reconectar una red (avisa por correo; se hace en buffer.com con dos clics).
- Que Google, Buffer o las redes cambien sus condiciones.
- Que Google pida volver a autorizar YouTube (llega un correo): abrir «AUTORIZAR YOUTUBE» en el escritorio y seguir los pasos.
- Los avisos ya resueltos conviene cerrarlos en GitHub: mientras uno siga abierto, no se manda otro correo con el mismo título.

## Controles manuales (opcionales)

- Quitar un vídeo: borrarlo de la cola en buffer.com antes de su hora.
- Lanzar la tirada a mano: GitHub → Actions → Tirada semanal → Run workflow.
- Publicar un vídeo suelto ya subido: Actions → Publicar un vídeo suelto.
