"""Consulta local, sem AWS: python -m tjsp_cjsg --livre "dano moral"."""

from __future__ import annotations

import argparse
import json
import sys

from tjsp_cjsg.search import SearchError, SearchParams, search


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Consulta uma página de jurisprudência. Sem --tribunal, a busca é o TJSP.",
    )
    parser.add_argument("--livre", default="")
    parser.add_argument("--ementa", default="")
    parser.add_argument("--processo", default="")
    parser.add_argument("--aspas", action="store_true")
    parser.add_argument("--classe", default="")
    parser.add_argument("--assunto", default="")
    parser.add_argument("--orgao-julgador", default="")
    parser.add_argument("--comarca", default="")
    parser.add_argument("--inicio", default="")
    parser.add_argument("--fim", default="")
    parser.add_argument("--tipo", default="A", choices=("A", "D"))
    parser.add_argument("--pagina", type=int, default=1)
    parser.add_argument("--tribunal", default="", help="TJSP, TJAC, TJAL, TJAM, TJMS ou TRT15.")
    args = parser.parse_args(argv)
    params = SearchParams(
        livre=args.livre,
        ementa=args.ementa,
        processo=args.processo,
        aspas=args.aspas,
        classe=args.classe,
        assunto=args.assunto,
        orgao_julgador=args.orgao_julgador,
        comarca=args.comarca,
        inicio=args.inicio,
        fim=args.fim,
        tipo=args.tipo,
        pagina=args.pagina,
        tribunal=args.tribunal,
    )
    try:
        json.dump(search(params), sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
    except SearchError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
