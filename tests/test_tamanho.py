"""Os arquivos de código ficam pequenos. Um arquivo acima do limite só pode diminuir."""

import os
from fnmatch import fnmatch
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
IGNORADAS = {"node_modules", "cdk.out", "__pycache__", ".venv", "dist", "fixtures"}
LIMITE = 400
LIMITE_DE_TESTE = 500
PASTAS = {
    "src": ("*.py",),
    "infra": ("*.py",),
    "scripts": ("*.py",),
    "tests": ("*.py",),
    "web/src": ("*.ts", "*.tsx", "*.css"),
}

# Arquivos que já passavam do limite. O número é o teto; ao dividir o arquivo, baixe ou tire a linha.
EXCECOES = {
    "web/src/styles.css": 1967,
    "web/src/Workspace.tsx": 1461,
    "src/tjsp_cjsg/infra/api/chat.py": 1435,
    "web/src/interacoes.css": 1096,
    "src/tjsp_cjsg/dominio/entidade/linguagem.py": 892,
    "web/src/Answer.tsx": 754,
    "infra/stack.py": 699,
    "src/tjsp_cjsg/casos_de_uso/consulta/resposta.py": 636,
    "tests/test_tribunais.py": 584,
    "src/tjsp_cjsg/infra/busca/estados.py": 517,
    "web/src/formatAnswer.ts": 503,
    "src/tjsp_cjsg/infra/busca/pesquisa.py": 498,
    "src/tjsp_cjsg/infra/mcp/oauth.py": 483,
    "web/src/Comandos.tsx": 481,
    "web/src/Documentos.tsx": 476,
}


def _arquivos() -> dict[str, int]:
    contagem = {}
    for pasta, padroes in PASTAS.items():
        for atual, subpastas, nomes in os.walk(RAIZ / pasta):
            subpastas[:] = [nome for nome in subpastas if nome not in IGNORADAS]
            for nome in nomes:
                if any(fnmatch(nome, padrao) for padrao in padroes):
                    caminho = Path(atual) / nome
                    relativo = caminho.relative_to(RAIZ).as_posix()
                    contagem[relativo] = len(caminho.read_text(encoding="utf-8").splitlines())
    return contagem


def _limite(caminho: str) -> int:
    return LIMITE_DE_TESTE if caminho.startswith("tests/") else LIMITE


def test_no_file_grows_past_its_limit():
    acima = {
        caminho: linhas
        for caminho, linhas in _arquivos().items()
        if linhas > EXCECOES.get(caminho, _limite(caminho))
    }
    assert acima == {}, "Divida o arquivo por responsabilidade antes de crescer mais."


def test_each_exception_is_still_needed():
    contagem = _arquivos()
    sobrando = {
        caminho: contagem.get(caminho)
        for caminho, teto in EXCECOES.items()
        if contagem.get(caminho, 0) <= _limite(caminho) or contagem.get(caminho, 0) < teto
    }
    assert sobrando == {}, "Um arquivo diminuiu: baixe o teto em EXCECOES, ou tire a linha se já cabe no limite."
