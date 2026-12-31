"""Publica en YouTube con la API oficial (sin Buffer): sube cada vídeo en privado con su hora y YouTube lo hace público solo.
Buffer dejó de publicar en YouTube con el plan gratis el 29-dic-2026; TikTok e Instagram siguen yendo por Buffer.

Se puede lanzar las veces que haga falta: mira qué hay ya en el canal y sube solo lo que falte. Lee las listas que dejan los otros flujos en
la web (tirada.json y docu-*.json) y, si algo no ha salido, deja informe-youtube.md y ok=no en $GITHUB_OUTPUT para mandar UN correo.
Uso: YOUTUBE_OAUTH='{"client_id","client_secret","es","en"}' MEDIA_BASE=https://... python -m nutria.youtube [--prueba] [--extra docu-en-2026-12-30]"""
import argparse
import datetime as dt
import json
import os
import sys
import time

import requests

from .horario import MADRID, momento

API = 'https://www.googleapis.com/youtube/v3'
SUBIDA = 'https://www.googleapis.com/upload/youtube/v3/videos'
CANALES = {'es': ('La Nutria Roja', 'UCYBRd4-WO871UN7Yqn-nSPg'), 'en': ('The Red Otter', 'UCu6T5HbDJiAp3Q1nHeVjufw')}
DIAS = 8
ESTRENO = dt.datetime(2026, 12, 31, tzinfo=MADRID)            # lo anterior iba por Buffer: ni se sube ni se avisa


class Permiso(Exception):
    """Google ya no acepta el permiso: hay que volver a autorizar el canal."""


class Canal:
    def __init__(s, idioma, oauth):
        s.idioma, s.nombre, s.id = idioma, *CANALES[idioma]
        r = requests.post('https://oauth2.googleapis.com/token', timeout=60, data={
            'client_id': oauth['client_id'], 'client_secret': oauth['client_secret'], 'refresh_token': oauth[idioma], 'grant_type': 'refresh_token'})
        if r.status_code in (400, 401):
            raise Permiso(r.json().get('error', '?'))
        r.raise_for_status()
        s.cab = {'Authorization': 'Bearer ' + r.json()['access_token']}

    def leer(s, recurso, **p):
        for i in range(4):
            r = requests.get(f'{API}/{recurso}', params=p, headers=s.cab, timeout=60)
            if r.status_code < 500 and r.status_code != 429:
                break
            time.sleep(5 * 2 ** i)
        if r.status_code != 200:
            raise RuntimeError(f'YouTube {r.status_code}: {error(r)}')
        return r.json()

    def videos(s):
        """Los últimos 50 vídeos del canal, también los privados y los programados."""
        mio = s.leer('channels', part='contentDetails', mine='true').get('items') or []
        if not mio or mio[0]['id'] != s.id:                      # nunca subir al canal equivocado
            raise RuntimeError(f"el permiso guardado no es del canal {s.nombre} (es de {mio[0]['id'] if mio else 'ninguno'})")
        lista = mio[0]['contentDetails']['relatedPlaylists']['uploads']
        ids = [x['contentDetails']['videoId'] for x in s.leer('playlistItems', part='contentDetails', playlistId=lista, maxResults=50).get('items', [])]
        return s.leer('videos', part='snippet,status', id=','.join(ids), maxResults=50).get('items', []) if ids else []

    def subir(s, v, datos):
        estado = {'selfDeclaredMadeForKids': False}
        if v['cuando'] > ahora() + dt.timedelta(minutes=10):
            estado.update(privacyStatus='private', publishAt=v['cuando'].astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
        else:
            estado['privacyStatus'] = 'public'
        if v.get('ia'):
            estado['containsSyntheticMedia'] = True
        cuerpo = {'snippet': {'title': limpio(v['titulo'])[:100], 'description': limpio(v['descripcion'])[:4900], 'categoryId': '27',
                              'tags': [v['clave']], 'defaultLanguage': s.idioma}, 'status': estado}
        r = requests.post(SUBIDA, params={'uploadType': 'resumable', 'part': 'snippet,status', 'notifySubscribers': 'true'}, json=cuerpo, timeout=60,
                          headers={**s.cab, 'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(len(datos))})
        if r.status_code != 200:
            raise RuntimeError(f'YouTube {r.status_code}: {error(r)}')
        # Un solo envío y SIN repetirlo a ciegas: si se corta, el siguiente turno mira el canal antes de volver a subir (así no hay duplicados).
        r = requests.put(r.headers['Location'], data=datos, headers={**s.cab, 'Content-Type': 'video/mp4'}, timeout=900)
        if r.status_code not in (200, 201):
            raise RuntimeError(f'YouTube {r.status_code}: {error(r)}')
        return r.json()


def error(r):
    try:
        e = r.json()['error']
        return f"{(e.get('errors') or [{}])[0].get('reason', '')} {e.get('message', '')}"[:200].strip()
    except Exception:
        return r.text[:200]


def ahora():
    return dt.datetime.now(MADRID)


def limpio(t):
    return (t or '').replace('<', '‹').replace('>', '›').strip()     # YouTube rechaza esos dos signos


def pendientes(tirada, docus, extra=()):
    """Todo lo que debe estar en YouTube: efemérides (13:30) y documentales (19:00) de la semana que viene, más las de las últimas horas."""
    out = []
    for v in tirada:
        if v.get('ok'):
            f = dt.date.fromisoformat(v['fecha'])
            out.append({**v, 'canal': 'es', 'clave': f'efemeride-{f}', 'archivo': f"{v.get('archivo') or f}.mp4", 'cuando': momento('youtube', f)})
    for v in docus:
        if v.get('ok'):
            f, idioma = dt.date.fromisoformat(v['fecha']), v.get('idioma', 'es')
            clave = f"docu-{'en-' if idioma == 'en' else ''}{f}"
            out.append({**v, 'canal': idioma, 'clave': clave, 'archivo': v.get('archivo') or clave + '.mp4',
                        'cuando': ahora() if clave in extra else dt.datetime(f.year, f.month, f.day, 19, 0, tzinfo=MADRID), 'extra': clave in extra})
    t = ahora()
    return [v for v in out if v['cuando'] and (v.get('extra') or max(t - dt.timedelta(hours=30), ESTRENO) < v['cuando'] < t + dt.timedelta(days=DIAS))]


def ya_esta(v, videos):
    for y in videos:
        s = y['snippet']
        if v['clave'] in (s.get('tags') or []) or s['title'].strip() == limpio(v['titulo'])[:100]:
            return y
    return None


def revisar(v, y):
    """Motivo por el que un vídeo que ya está en el canal no saldrá (o no ha salido); None si está bien."""
    st = y['status']
    if st.get('uploadStatus') in ('failed', 'rejected', 'deleted'):
        return f"YouTube lo ha rechazado ({st.get('failureReason') or st.get('rejectionReason') or st['uploadStatus']})"
    if st.get('privacyStatus') == 'public':
        return None
    if st.get('publishAt'):
        sale = dt.datetime.fromisoformat(st['publishAt'].replace('Z', '+00:00'))      # la hora que manda es la que tiene puesta el vídeo
        return 'su hora ha pasado y sigue sin ser público' if sale < ahora() - dt.timedelta(hours=1) else None
    return f"está en «{st.get('privacyStatus')}» y sin programar"


def procesar(lista, oauth, base, prueba=False):
    malos, hechos = [], []
    for idioma, (nombre, _) in CANALES.items():
        toca = sorted((v for v in lista if v['canal'] == idioma), key=lambda v: v['cuando'])
        if not toca:
            continue
        try:
            canal = Canal(idioma, oauth); videos = canal.videos()
        except Permiso as e:
            malos.append(f'- **{nombre}**: Google pide volver a autorizar el canal ({e}). Abre «AUTORIZAR YOUTUBE» en tu escritorio.'); continue
        except Exception as e:
            malos.append(f'- **{nombre}**: no pude entrar en YouTube ({str(e)[:200]})'); continue
        for v in toca:
            hora = f"{v['cuando']:%d/%m %H:%M}"
            y = ya_esta(v, videos)
            if y:
                motivo = revisar(v, y)
                print(f"{'✖' if motivo else '⏭'} {nombre} {hora} {v['titulo']}: {motivo or 'ya está en YouTube'}")
                if motivo:
                    malos.append(f"- **{nombre}** · {hora} · «{v['titulo']}»: {motivo}")
                continue
            if v['cuando'] < ahora() - dt.timedelta(hours=12) and not v.get('extra'):
                print(f"✖ {nombre} {hora} {v['titulo']}: no se subió a tiempo")
                malos.append(f"- **{nombre}** · {hora} · «{v['titulo']}»: no se subió a tiempo"); continue
            if prueba:
                print(f"(prueba) subiría {nombre} {hora} {v['archivo']} «{v['titulo']}»"); continue
            try:
                r = requests.get(f"{base}/{v['archivo']}", timeout=300); r.raise_for_status()
                if len(r.content) < 100000:
                    raise RuntimeError('el vídeo de la web está vacío')
                y = canal.subir(v, r.content)
                motivo = revisar(v, y)
                if motivo:
                    raise RuntimeError(motivo)
                hechos.append(y['id']); videos.append(y)
                print(f"✔ {nombre} {hora} {v['titulo']}: https://youtube.com/shorts/{y['id']}", flush=True)
            except Exception as e:
                print(f"✖ {nombre} {hora} {v['titulo']}: {str(e)[:250]}")
                # si aún queda tiempo, el siguiente turno lo repite solo: solo se avisa cuando faltan menos de 6 h
                if v['cuando'] < ahora() + dt.timedelta(hours=6):
                    malos.append(f"- **{nombre}** · {hora} · «{v['titulo']}»: {str(e)[:250]}")
    return hechos, malos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--prueba', action='store_true', help='no sube nada, solo enseña')
    ap.add_argument('--extra', default='', help='documentales atrasados que se publican ya (docu-en-AAAA-MM-DD, separados por comas)')
    a = ap.parse_args()
    base = os.environ['MEDIA_BASE'].rstrip('/')
    extra = {x.strip() for x in a.extra.split(',') if x.strip()}
    tirada = requests.get(f'{base}/tirada.json', timeout=60); tirada.raise_for_status()
    hoy, docus = ahora().date(), []
    for clave in {f"docu-{i}{hoy + dt.timedelta(days=n)}" for n in range(-2, DIAS) for i in ('', 'en-')} | extra:
        r = requests.get(f'{base}/{clave}.json', timeout=60)
        if r.status_code == 200:
            docus.append(r.json())
        elif r.status_code != 404 or clave in extra:
            raise SystemExit(f'No pude leer {clave}.json ({r.status_code})')
    lista = pendientes(tirada.json(), docus, extra)
    if os.environ.get('YOUTUBE_OAUTH'):
        hechos, malos = procesar(lista, json.loads(os.environ['YOUTUBE_OAUTH']), base, a.prueba)
    else:
        hechos, malos = [], []
        print('YOUTUBE_OAUTH aún no está puesto: no puedo subir nada')
        if hoy >= dt.date(2027, 1, 2):                                       # hasta el día 3 ya está programado a mano en YouTube Studio
            malos = ['- Falta autorizar YouTube: abre «AUTORIZAR YOUTUBE» en tu escritorio.']
    titulo = '📺 YouTube necesita atención' if malos else 'YouTube al día'
    texto = '\n'.join([f'# {titulo}', '', *malos, '', f'Subidos ahora: {len(hechos)}. TikTok e Instagram van aparte (Buffer) y no dependen de esto.']) + '\n'
    open('informe-youtube.md', 'w').write(texto); print(texto)
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
            f.write(f"titulo={titulo}\nok={'no' if malos else 'si'}\n")


if __name__ == '__main__':
    main()
