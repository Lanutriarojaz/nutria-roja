"""Pruebas de lo que no puede fallar: horarios de YouTube, qué falta por hacer y no duplicar. Uso: python -m pytest -q tests"""
import datetime as dt
import json
import sys

from nutria import horario, plan, publicar

M = horario.MADRID
D = dt.date


def test_todas_las_redes_a_las_13_30():
    for d in (D(2026, 12, 31), D(2027, 1, 4), D(2027, 7, 1)):
        assert all(f"{horario.momento(r, d):%d %H:%M}" == f'{d:%d} 13:30' for r in ('youtube', 'tiktok', 'instagram'))


def a(*x): return dt.datetime(*x, tzinfo=M)
SI, NO = (lambda f: True), (lambda f: False)
SEM = [f'2026-12-{d}' for d in range(21, 28)]


def test_plan_efemerides():
    hecha = [{'fecha': f, 'ok': True} for f in SEM]
    assert plan.efemerides(a(2026, 12, 20, 19, 0), [], SI) == []                       # domingo antes del atajo: no se adelanta
    assert plan.efemerides(a(2026, 12, 20, 22, 7), [], SI) == SEM
    assert plan.efemerides(a(2026, 12, 20, 22, 7), [], NO) == SEM[:1]                  # sin guiones: solo asegura el lunes
    assert plan.efemerides(a(2026, 12, 21, 1, 37), hecha[:1], NO) == SEM[1:]           # de madrugada, Gemini hace el resto
    assert plan.efemerides(a(2026, 12, 21, 1, 37), hecha, NO) == []
    roto = [dict(v, ok=v['fecha'] != '2026-12-24') for v in hecha]
    assert plan.efemerides(a(2026, 12, 22, 4, 0), roto, NO) == ['2026-12-24']          # repara solo el día roto
    assert plan.efemerides(a(2026, 12, 24, 15, 0), roto, NO) == []                     # ya pasó


def test_plan_documental_aguanta_20h_de_retraso():
    hechos = set()
    for dia in range(21, 26):                                  # cada turno llega 20 h tarde: aun así se hacen los tres
        for h in (2, 8, 13):
            f = plan.documental(a(2026, 12, dia, h, 23) + dt.timedelta(hours=20) - dt.timedelta(days=1), hechos, NO)
            if f: hechos.add(f)
    assert hechos == {'2026-12-21', '2026-12-23', '2026-12-25'}
    assert plan.documental(a(2026, 12, 20, 13, 23), set(), NO) is None                 # domingo: espera el guion
    assert plan.documental(a(2026, 12, 21, 18, 30), set(), NO) is None                 # ya no llega


def test_llegada():
    falta1 = lambda f: f != '2026-12-27'
    assert plan.llegada('efemeride', a(2026, 12, 20, 20, 2), SI) == (True, '2026-12-21')
    assert plan.llegada('efemeride', a(2026, 12, 20, 20, 2), falta1)[0] is False
    assert plan.llegada('documental', a(2026, 12, 20, 20, 31), falta1) == (True, '2026-12-21')


def test_fusionar_no_pierde_dias_buenos():
    prev = [{'fecha': '2026-12-21', 'ok': True, 't': 1}, {'fecha': '2026-12-22', 'ok': False}]
    r = plan.fusionar(prev, [{'fecha': '2026-12-21', 'ok': False}, {'fecha': '2026-12-22', 'ok': True, 't': 2}])
    assert [(v['fecha'], v['ok']) for v in r] == [('2026-12-21', True), ('2026-12-22', True)]


class Buffer:
    """Imita a Buffer gratis: 1 vídeo de YouTube por día natural al programar."""
    def __init__(s): s.cola = []
    def __call__(s, q, v=None):
        if 'createPost' in q:
            i = v['input']
            if i['channelId'] == 'youtube' and any(c == 'youtube' and d[:10] == i['dueAt'][:10] for c, d in s.cola):
                return {'createPost': {'message': 'maximum number of posts YouTube allows in a day (1)'}}
            s.cola.append((i['channelId'], i['dueAt'])); return {'createPost': {'post': {'id': 'x', 'dueAt': i['dueAt']}}}
        if 'channels' in q:
            return {'channels': [{'id': r, 'name': r, 'service': r, 'isQueuePaused': False} for r in ('tiktok', 'youtube', 'instagram')]}
        if 'posts' in q:
            return {'posts': {'edges': [{'node': {'id': 'x', 'dueAt': d, 'channelId': c}} for c, d in s.cola]}}
        return {'account': {'organizations': [{'id': 'o', 'name': 'o'}]}}


def test_publicar_dos_veces_no_duplica_y_youtube_no_va_por_buffer(tmp_path, monkeypatch):
    from docu import encargos, publicar as dp
    b = Buffer(); monkeypatch.setattr(publicar, 'gql', b); monkeypatch.setattr(dp, 'gql', b)
    monkeypatch.setenv('MEDIA_BASE', 'https://x'); monkeypatch.setattr(encargos, 'HISTORIAL', str(tmp_path / 'h.json'))
    lunes = dt.date.today() + dt.timedelta(days=14 - dt.date.today().weekday())
    dias = [(lunes + dt.timedelta(days=n)).isoformat() for n in range(7)]
    t = tmp_path / 't.json'; t.write_text(json.dumps([{'ok': True, 'fecha': f, 'titulo': 't', 'descripcion': 'd'} for f in dias]))
    monkeypatch.setattr(sys, 'argv', ['x', str(t)])
    publicar.main(); n = len(b.cola); publicar.main()
    assert len(b.cola) == n == 14 and {c for c, _ in b.cola} == {'tiktok', 'instagram'}
    for idioma, redes in (('es', 2), ('en', 2)):
        c = Buffer(); monkeypatch.setattr(publicar, 'gql', c); monkeypatch.setattr(dp, 'gql', c)
        j = tmp_path / f'{idioma}.json'
        j.write_text(json.dumps({'ok': True, 'idioma': idioma, 'fecha': dias[0], 'titulo': 't', 'descripcion': 'd', 'topic_id': 'a', 'tema': 'a'}))
        monkeypatch.setattr(sys, 'argv', ['x', str(j)]); dp.main()
        assert len(c.cola) == redes


class R:
    def __init__(s, j=None, code=200, content=b'', headers=None): s.j, s.status_code, s.content, s.headers, s.text = j, code, content, headers or {}, str(j)
    def json(s): return s.j
    def raise_for_status(s):
        if s.status_code >= 400: raise RuntimeError(s.status_code)


class YouTube:
    """Imita la API de YouTube: dos canales, subida en dos pasos y permiso que puede caducar."""
    RequestException = Exception
    def __init__(s): s.v, s.caducado, s.falla, s.meta = {'es': [], 'en': []}, set(), 0, None
    def quien(s, h): return h['Authorization'].split()[-1]
    def post(s, url, data=None, params=None, json=None, headers=None, timeout=None):
        if 'oauth2' in url:
            i = data['refresh_token']
            return R({'error': 'invalid_grant'}, 400) if i in s.caducado else R({'access_token': i})
        s.meta = json; return R({}, headers={'Location': 'https://subida'})
    def put(s, url, data=None, headers=None, timeout=None):
        if s.falla: s.falla -= 1; return R({'error': {'message': 'boom'}}, 503)
        i = s.quien(headers); y = {'id': f'{i}{len(s.v[i])}', **s.meta}; y['status']['uploadStatus'] = 'uploaded'; s.v[i].insert(0, y); return R(y)
    def get(s, url, params=None, headers=None, timeout=None):
        if url.startswith('https://web'): return R(content=b'x' * 200000)
        i = s.quien(headers)
        if url.endswith('channels'): return R({'items': [{'id': yt.CANALES[i][1], 'contentDetails': {'relatedPlaylists': {'uploads': 'U'}}}]})
        if url.endswith('playlistItems'): return R({'items': [{'contentDetails': {'videoId': y['id']}} for y in s.v[i]]})
        return R({'items': s.v[i]})


from nutria import youtube as yt
OAUTH = {'client_id': 'c', 'client_secret': 's', 'es': 'es', 'en': 'en'}


def preparar(monkeypatch, cuando):
    f = YouTube(); monkeypatch.setattr(yt, 'requests', f); monkeypatch.setattr(yt, 'ahora', lambda: cuando)
    tirada = [{'ok': True, 'fecha': f'2027-01-{d:02d}', 'titulo': f'Título {d}', 'descripcion': 'Texto <b>'} for d in range(4, 11)] + [{'ok': False, 'fecha': '2027-01-05'}]
    docus = [{'ok': True, 'fecha': '2027-01-04', 'idioma': i, 'titulo': f'Docu {i}', 'descripcion': 'd', 'ia': True} for i in ('es', 'en')]
    return f, tirada, docus


def test_youtube_programa_todo_y_no_duplica(monkeypatch):
    f, t, d = preparar(monkeypatch, a(2027, 1, 3, 21, 0))
    hechos, malos = yt.procesar(yt.pendientes(t, d), OAUTH, 'https://web')
    assert (len(hechos), malos, len(f.v['es']), len(f.v['en'])) == (9, [], 8, 1)
    horas = {y['snippet']['tags'][0]: y['status']['publishAt'] for y in f.v['es'] + f.v['en']}
    assert horas['efemeride-2027-01-04'] == '2027-01-04T12:30:00Z' and horas['docu-2027-01-04'] == horas['docu-en-2027-01-04'] == '2027-01-04T18:00:00Z'
    assert all(y['status']['privacyStatus'] == 'private' for y in f.v['es']) and '<' not in f.v['es'][0]['snippet']['description']
    assert yt.procesar(yt.pendientes(t, d), OAUTH, 'https://web') == ([], []) and len(f.v['es']) == 8


def test_youtube_respeta_lo_subido_a_mano(monkeypatch):
    f, t, d = preparar(monkeypatch, a(2026, 12, 31, 14, 45))                          # subido en Studio para las 15:00, sin etiqueta
    f.v['es'] = [{'id': 'm', 'snippet': {'title': 'Andy 🎸'}, 'status': {'privacyStatus': 'private', 'publishAt': '2026-12-31T14:00:00Z', 'uploadStatus': 'processed'}}]
    lista = yt.pendientes([{'ok': True, 'fecha': '2026-12-31', 'titulo': 'Andy 🎸', 'descripcion': 'x'}], [])
    assert yt.procesar(lista, OAUTH, 'https://web') == ([], []) and len(f.v['es']) == 1
    monkeypatch.setattr(yt, 'ahora', lambda: a(2026, 12, 31, 17, 0))                  # pasó su hora y sigue privado: avisa
    assert 'sigue sin ser público' in yt.procesar(lista, OAUTH, 'https://web')[1][0]


def test_youtube_fallos(monkeypatch):
    f, t, d = preparar(monkeypatch, a(2027, 1, 3, 21, 0)); f.falla = 1
    h, malos = yt.procesar(yt.pendientes(t, d), OAUTH, 'https://web')
    assert len(h) == 8 and malos == []                                                 # queda tiempo: lo repite el siguiente turno sin correo
    assert len(yt.procesar(yt.pendientes(t, d), OAUTH, 'https://web')[0]) == 1
    f.caducado = {'en'}
    h, malos = yt.procesar(yt.pendientes(t, d), OAUTH, 'https://web')
    assert len(malos) == 1 and 'volver a autorizar' in malos[0]
    f, t, d = preparar(monkeypatch, a(2027, 1, 3, 21, 0))
    monkeypatch.setitem(yt.CANALES, 'es', ('La Nutria Roja', 'OTRO')); f2 = yt.CANALES; real = dict(f2)
    monkeypatch.setattr(YouTube, 'get', lambda s, url, **k: R({'items': [{'id': 'EQUIVOCADO', 'contentDetails': {}}]}))
    h, malos = yt.procesar(yt.pendientes(t, d), OAUTH, 'https://web')
    assert h == [] and all('no es del canal' in m for m in malos) and not f.v['es']


def test_youtube_extra_sale_ya(monkeypatch):
    f, _, _ = preparar(monkeypatch, a(2026, 12, 31, 12, 0))
    tib = {'ok': True, 'fecha': '2026-12-25', 'idioma': 'en', 'titulo': 'Sharks', 'descripcion': 'd'}
    assert yt.pendientes([], [tib]) == []
    yt.procesar(yt.pendientes([], [tib], {'docu-en-2026-12-25'}), OAUTH, 'https://web')
    assert f.v['en'][0]['status']['privacyStatus'] == 'public'


def test_youtube_ignora_lo_anterior_al_estreno(monkeypatch):
    preparar(monkeypatch, a(2026, 12, 31, 11, 0))
    assert [v['fecha'] for v in yt.pendientes([{'ok': True, 'fecha': f, 'titulo': 't', 'descripcion': ''} for f in ('2026-12-30', '2026-12-31')], [])] == ['2026-12-31']
