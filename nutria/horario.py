"""A qué hora sale cada efeméride: siempre a las 13:30 de Madrid en las tres redes.
(Del 21-dic-2026 al 3-ene-2027 YouTube salió cada día 5 minutos más tarde por el límite de Buffer. Ya no hace falta: YouTube va directo, sin Buffer.)"""
import datetime as dt
from zoneinfo import ZoneInfo

MADRID, UTC = ZoneInfo('Europe/Madrid'), ZoneInfo('UTC')


def momento(servicio, dia, hh=13, mm=30):
    """Cuándo sale la efeméride de `dia` en esa red (con zona horaria)."""
    return dt.datetime(dia.year, dia.month, dia.day, hh, mm, tzinfo=MADRID)


def es_efemeride(hora):
    """¿Un post en cola a esta hora local (HH:MM) es la efeméride? El documental sale a las 19:00 y Tele-Dimensional a las 13:00."""
    return '13:15' <= hora < '17:30' or '12:30' <= hora < '12:59'
