"""Inicia a instalação existente, sem atualizar ou substituir dependências."""
import argparse
import json
import runpy
import sys
from ponte_n1 import edit_capabilities


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--diagnostico', action='store_true')
    args = parser.parse_args()
    capabilities = edit_capabilities()
    print(json.dumps({'python': sys.executable, **capabilities}, ensure_ascii=False, indent=2), flush=True)
    if args.diagnostico:
        return 0 if capabilities['basic'] or capabilities['custom'] or capabilities['remotion'] else 1
    if not any(capabilities[mode] for mode in ('basic', 'custom', 'remotion')):
        print('Nenhum motor disponível. Consulte as dependências acima. As instalações existentes foram preservadas.')
        return 1
    runpy.run_path(__file__.replace('iniciar_n1.py', 'ponte_n1.py'), run_name='__main__')
    return 0


if __name__ == '__main__':
    sys.exit(main())
