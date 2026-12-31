"""Quita de la cola de Buffer los posts de YOUTUBE que siguen programados (ya van directos a YouTube). No toca TikTok, Instagram ni lo publicado.
Uso: BUFFER_API_KEY=... python -m nutria.quitar_youtube [--borrar] AAAA-MM-DD [AAAA-MM-DD ...]   (sin --borrar solo enseña)"""
import sys

from nutria import publicar
from nutria.rescate import en_cola


def main():
    borrar, fechas = '--borrar' in sys.argv, {a for a in sys.argv[1:] if not a.startswith('--')}
    chs = {}
    for o in publicar.gql('query { account { organizations { id } } }')['account']['organizations']:
        for c in publicar.gql('query($o: OrganizationId!) { channels(input: {organizationId: $o}) { id name service } }', {'o': o['id']})['channels']:
            if c['service'] == 'youtube':
                chs['youtube'] = c
    for pid, _, red, dia, hora, texto in en_cola(chs, fechas):
        assert red == 'youtube'
        r = publicar.gql('mutation($id: PostId!) { deletePost(input: {id: $id}) { __typename } }', {'id': pid}) if borrar else 'solo mirar'
        print(f'{dia} {hora} {red} «{texto}» → {r}')
    if borrar:
        quedan = en_cola(chs, fechas)
        print('Quedan en cola:', len(quedan))
        if quedan:
            sys.exit(1)


if __name__ == '__main__':
    main()
